import sys

from awsglue.utils import getResolvedOptions
from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    avg,
    coalesce,
    col,
    concat_ws,
    countDistinct,
    current_timestamp,
    date_trunc,
    date_format,
    explode_outer,
    hour,
    lit,
    max as spark_max,
    min as spark_min,
    regexp_extract,
    sha2,
    sum as spark_sum,
    to_date,
    to_timestamp,
    when,
)


EVENT_TYPE_TO_CHANNEL = {
    "https://api.calendly.com/event_types/d639ecd3-8718-4068-955a-436b10d72c78": "facebook_paid_ads",
    "https://api.calendly.com/event_types/dbb4ec50-38cd-4bcd-bbff-efb7b5a6f098": "youtube_paid_ads",
    "https://api.calendly.com/event_types/bb339e98-7a67-4af2-b584-8dbf95564312": "tiktok_paid_ads",
}


def delta_path(bucket: str, table_path: str) -> str:
    return f"s3://{bucket}/{table_path}"


def table_ident(database: str, table: str) -> str:
    return f"`{database}`.`{table}`"


def write_delta_table(frame, database: str, table: str, location: str) -> None:
    frame.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(location)


def add_channel_mapping(frame):
    mapped = None
    for event_type_uri, channel in EVENT_TYPE_TO_CHANNEL.items():
        condition = col("event_type_uri") == lit(event_type_uri)
        mapped = when(condition, lit(channel)) if mapped is None else mapped.when(condition, lit(channel))
    return mapped.otherwise(coalesce(col("utm_source"), lit("unknown")))


def build_silver_invitees(spark: SparkSession, bucket: str):
    bronze_path = delta_path(bucket, "bronze/calendly_webhook_events")
    raw = spark.read.option("recursiveFileLookup", "true").option("multiLine", "true").json(bronze_path)
    memberships = explode_outer(col("payload.scheduled_event.event_memberships")).alias("membership")
    flattened = raw.select(
        col("event").alias("webhook_event"),
        col("created_at").alias("webhook_created_at"),
        col("payload.uri").alias("invitee_uri"),
        col("payload.email").alias("invitee_email"),
        col("payload.name").alias("invitee_name"),
        col("payload.status").alias("status"),
        col("payload.rescheduled").alias("rescheduled"),
        col("payload.timezone").alias("timezone"),
        col("payload.created_at").alias("booking_created_at"),
        col("payload.tracking.utm_source").alias("utm_source"),
        col("payload.tracking.utm_campaign").alias("utm_campaign"),
        col("payload.tracking.utm_medium").alias("utm_medium"),
        col("payload.tracking.utm_content").alias("utm_content"),
        col("payload.tracking.utm_term").alias("utm_term"),
        col("payload.scheduled_event.uri").alias("meeting_id"),
        col("payload.scheduled_event.name").alias("event_name"),
        col("payload.scheduled_event.event_type").alias("event_type_uri"),
        col("payload.scheduled_event.start_time").alias("meeting_start_time"),
        memberships,
    )

    employee_uri = col("membership.user")
    enriched = (
        flattened.withColumn("employee_id", regexp_extract(employee_uri, r"([^/]+)$", 1))
        .withColumn("employee_email", col("membership.user_email"))
        .withColumn("employee_name", col("membership.user_name"))
        .withColumn("booking_timestamp", to_timestamp("booking_created_at"))
        .withColumn("booking_date", to_date("booking_timestamp"))
        .withColumn("meeting_start_timestamp", to_timestamp("meeting_start_time"))
        .withColumn("meeting_date", to_date("meeting_start_timestamp"))
        .withColumn("meeting_hour", hour("meeting_start_timestamp"))
        .withColumn("day_of_week", date_format("meeting_start_timestamp", "EEEE"))
        .withColumn("source", coalesce(col("utm_source"), lit("unknown")))
        .withColumn("campaign", coalesce(col("utm_campaign"), col("utm_source"), lit("unknown")))
        .withColumn("channel", add_channel_mapping(flattened))
        .withColumn("invitee_email_hash", sha2(coalesce(col("invitee_email"), lit("")), 256))
        .withColumn(
            "booking_id",
            sha2(concat_ws("|", col("invitee_uri"), col("meeting_id"), col("employee_id")), 256),
        )
        .withColumn("ingested_at", current_timestamp())
    )

    return enriched.select(
        "booking_id",
        "invitee_uri",
        "meeting_id",
        "event_name",
        "event_type_uri",
        "source",
        "campaign",
        "channel",
        "utm_medium",
        "utm_content",
        "utm_term",
        "invitee_email_hash",
        "invitee_name",
        "booking_timestamp",
        "booking_date",
        "meeting_start_timestamp",
        "meeting_date",
        "meeting_hour",
        "day_of_week",
        "employee_id",
        "employee_email",
        "employee_name",
        "status",
        "rescheduled",
        "timezone",
        "ingested_at",
    )


def build_silver_spend(spark: SparkSession, bucket: str):
    bronze_path = delta_path(bucket, "bronze/marketing_spend")
    raw = spark.read.option("recursiveFileLookup", "true").option("multiLine", "true").json(bronze_path)
    return (
        raw.select(to_date("date").alias("date"), col("channel"), col("spend").cast("double").alias("spend"))
        .groupBy("date", "channel")
        .agg(spark_sum("spend").alias("spend"))
        .withColumn("ingested_at", current_timestamp())
    )


def write_gold_tables(invitees, spend, database: str, bucket: str):
    daily = (
        invitees.groupBy("booking_date", "source")
        .agg(countDistinct("booking_id").alias("bookings"))
        .orderBy("booking_date", "source")
    )
    write_delta_table(
        daily,
        database,
        "gold_daily_bookings_by_source",
        delta_path(bucket, "gold/daily_bookings_by_source"),
    )
    write_delta_table(daily, database, "gold_booking_trends", delta_path(bucket, "gold/booking_trends"))

    bookings_by_channel = (
        invitees.groupBy(col("booking_date").alias("date"), "channel")
        .agg(countDistinct("booking_id").alias("bookings"))
    )
    cpb = (
        spend.join(bookings_by_channel, ["date", "channel"], "left")
        .fillna({"bookings": 0})
        .withColumn("cpb", when(col("bookings") == 0, lit(None)).otherwise(col("spend") / col("bookings")))
        .orderBy("date", "channel")
    )
    write_delta_table(cpb, database, "gold_cost_per_booking", delta_path(bucket, "gold/cost_per_booking"))

    booking_summary = invitees.groupBy("source", "campaign", "channel").agg(
        countDistinct("booking_id").alias("total_bookings")
    )
    spend_summary = spend.groupBy("channel").agg(spark_sum("spend").alias("total_spend"))
    attribution = (
        booking_summary.join(spend_summary, "channel", "left")
        .fillna({"total_spend": 0.0})
        .withColumn(
            "cpb",
            when(col("total_bookings") == 0, lit(None)).otherwise(
                col("total_spend") / col("total_bookings")
            ),
        )
    )
    write_delta_table(
        attribution,
        database,
        "gold_channel_attribution",
        delta_path(bucket, "gold/channel_attribution"),
    )

    time_slots = invitees.groupBy("day_of_week", "meeting_hour", "channel").agg(
        countDistinct("booking_id").alias("bookings")
    )
    write_delta_table(time_slots, database, "gold_time_slot_volume", delta_path(bucket, "gold/time_slot_volume"))

    weekly = invitees.withColumn("week_start", to_date(date_trunc("week", col("meeting_date")))).groupBy(
        "employee_id", "employee_name", "week_start"
    ).agg(countDistinct("meeting_id").alias("weekly_meetings"))
    employee_load = weekly.groupBy("employee_id", "employee_name").agg(
        spark_sum("weekly_meetings").alias("total_meetings"),
        avg("weekly_meetings").alias("avg_meetings_per_week"),
        spark_max("weekly_meetings").alias("max_meetings"),
        spark_min("weekly_meetings").alias("min_meetings"),
    )
    write_delta_table(
        employee_load,
        database,
        "gold_employee_meeting_load",
        delta_path(bucket, "gold/employee_meeting_load"),
    )


def main():
    args = getResolvedOptions(sys.argv, ["DATA_LAKE_BUCKET", "DATABASE_NAME"])
    bucket = args["DATA_LAKE_BUCKET"]
    database = args["DATABASE_NAME"]
    spark = SparkSession.builder.getOrCreate()

    invitees = build_silver_invitees(spark, bucket)
    spend = build_silver_spend(spark, bucket)

    write_delta_table(invitees, database, "silver_calendly_invitees", delta_path(bucket, "silver/calendly_invitees"))
    write_delta_table(spend, database, "silver_marketing_spend", delta_path(bucket, "silver/marketing_spend"))
    write_gold_tables(invitees, spend, database, bucket)


if __name__ == "__main__":
    main()
