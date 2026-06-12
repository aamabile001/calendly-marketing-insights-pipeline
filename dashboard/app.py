from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

from dashboard.data_loader import DATA_ROOT, load_data, resolve_gold_source


ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


@st.cache_data
def cached_load_data(gold_uri: str) -> dict[str, pd.DataFrame]:
    return load_data(gold_uri)


st.set_page_config(page_title="Calendly Marketing Insights", layout="wide")
st.title("Calendly Marketing Insights")

gold_source = resolve_gold_source()
try:
    data = cached_load_data(gold_source)
except Exception:
    data = cached_load_data(str(DATA_ROOT / "gold"))

daily = data["daily"]
cpb = data["cpb"]
attribution = data["attribution"]
time_slots = data["time_slots"]
employee_load = data["employee_load"]

total_bookings = int(daily["bookings"].sum())
total_spend = float(cpb["spend"].sum())
avg_cpb = total_spend / total_bookings if total_bookings else 0.0

col1, col2, col3 = st.columns(3)
col1.metric("Total Bookings", f"{total_bookings:,}")
col2.metric("Total Spend", f"${total_spend:,.2f}")
col3.metric("Average CPB", f"${avg_cpb:,.2f}")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    [
        "Daily Bookings",
        "Cost Per Booking",
        "Booking Trend",
        "Attribution",
        "Time Slots",
        "Employee Load",
    ]
)

with tab1:
    st.plotly_chart(
        px.line(daily, x="booking_date", y="bookings", color="source", markers=True),
        use_container_width=True,
    )
    st.dataframe(daily, use_container_width=True)

with tab2:
    st.plotly_chart(px.bar(cpb, x="channel", y="cpb", color="channel"), use_container_width=True)
    st.dataframe(cpb.sort_values("cpb", na_position="last"), use_container_width=True)

with tab3:
    cumulative = daily.sort_values("booking_date").copy()
    cumulative["cumulative_bookings"] = cumulative.groupby("source")["bookings"].cumsum()
    st.plotly_chart(
        px.area(cumulative, x="booking_date", y="cumulative_bookings", color="source"),
        use_container_width=True,
    )

with tab4:
    st.dataframe(attribution, use_container_width=True)
    st.plotly_chart(
        px.bar(attribution, x="source", y="total_bookings", color="campaign"),
        use_container_width=True,
    )

with tab5:
    pivot = time_slots.pivot_table(
        values="bookings", index="day_of_week", columns="meeting_hour", aggfunc="sum", fill_value=0
    )
    st.plotly_chart(px.imshow(pivot, aspect="auto", color_continuous_scale="Blues"), use_container_width=True)
    st.plotly_chart(px.histogram(time_slots, x="meeting_hour", y="bookings"), use_container_width=True)

with tab6:
    st.plotly_chart(
        px.bar(employee_load, x="employee_name", y="avg_meetings_per_week"),
        use_container_width=True,
    )
    st.dataframe(employee_load, use_container_width=True)
