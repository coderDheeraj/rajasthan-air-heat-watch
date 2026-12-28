"""Shared helpers: district list and Open-Meteo fetching (no API key needed)."""
from __future__ import annotations

import csv
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
BRONZE = DATA / "bronze"
SILVER = DATA / "silver"
GOLD = DATA / "gold"
TZ = "Asia/Kolkata"

WEATHER_VARS = ["temperature_2m", "relative_humidity_2m", "apparent_temperature", "wind_speed_10m"]
AIR_VARS = ["pm2_5", "pm10", "us_aqi", "nitrogen_dioxide", "ozone"]

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
WEATHER_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


def load_districts() -> list[dict]:
    with open(ROOT / "config" / "districts.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _get(url: str, params: dict, retries: int = 4) -> list[dict]:
    last = None
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, params=params, timeout=90)
            if r.status_code == 429:  # rate limited: back off and retry
                raise RuntimeError("429 rate limited")
            r.raise_for_status()
            payload = r.json()
            return payload if isinstance(payload, list) else [payload]
        except Exception as exc:  # noqa: BLE001
            last = exc
            print(f"  {url.split('/')[2]} attempt {attempt} failed: {exc}", file=sys.stderr)
            time.sleep(5 * attempt)
    raise RuntimeError(f"Open-Meteo request failed: {last}")


def fetch_long(url: str, variables: list[str], districts: list[dict], **extra) -> list[dict]:
    """Fetch hourly variables for many districts in one call and return long rows:
    {district, ts, variable, value}."""
    params = {
        "latitude": ",".join(d["latitude"] for d in districts),
        "longitude": ",".join(d["longitude"] for d in districts),
        "hourly": ",".join(variables),
        "timezone": TZ,
        **extra,
    }
    rows: list[dict] = []
    for district, loc in zip(districts, _get(url, params)):
        hourly = loc.get("hourly", {})
        times = hourly.get("time", [])
        for var in variables:
            for ts, val in zip(times, hourly.get(var, [])):
                rows.append({"district": district["district"], "ts": ts, "variable": var, "value": val})
    return rows
