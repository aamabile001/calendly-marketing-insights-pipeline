from __future__ import annotations

import json
from datetime import date, timedelta

import requests


def day_minus_one(today: date | None = None) -> date:
    today = today or date.today()
    return today - timedelta(days=1)


def fetch_spend_for_date(template_url: str, spend_date: date) -> list[dict]:
    url = template_url.format(date=spend_date.isoformat())
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return response.json()


def fetch_available_spend(index_url: str, template_url: str, max_files: int = 30) -> list[dict]:
    index_response = requests.get(index_url, timeout=30)
    index_response.raise_for_status()
    file_names = index_response.json()
    if isinstance(file_names, dict):
        file_names = file_names.get("files", [])

    rows: list[dict] = []
    for file_name in sorted(file_names)[-max_files:]:
        spend_date = file_name.replace("spend_data_", "").replace(".json", "")
        response = requests.get(template_url.format(date=spend_date), timeout=30)
        response.raise_for_status()
        rows.extend(response.json())
    return rows


def load_spend_file(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)

