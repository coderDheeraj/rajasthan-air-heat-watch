# common stuff used by all scripts
import csv
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
BRONZE = DATA / "bronze"
SILVER = DATA / "silver"
GOLD = DATA / "gold"
TZ = "Asia/Kolkata"

weather_vars = ["temperature_2m", "relative_humidity_2m", "apparent_temperature", "wind_speed_10m"]
air_vars = ["pm2_5", "pm10", "us_aqi", "nitrogen_dioxide", "ozone"]

# open-meteo apis (free, no key)
forecast_url = "https://api.open-meteo.com/v1/forecast"
archive_url = "https://archive-api.open-meteo.com/v1/archive"
air_url = "https://air-quality-api.open-meteo.com/v1/air-quality"


def load_districts():
    with open(ROOT / "config" / "districts.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def get_json(url, params, tries=4):
    err = None
    for i in range(tries):
        try:
            r = requests.get(url, params=params, timeout=90)
            if r.status_code == 429:
                raise Exception("rate limit hit")
            r.raise_for_status()
            data = r.json()
            # api gives list when we pass multiple locations
            if isinstance(data, list):
                return data
            return [data]
        except Exception as e:
            err = e
            print("request failed, try", i + 1, ":", e)
            time.sleep(5 * (i + 1))
    raise Exception("open-meteo not working: " + str(err))


def fetch_long(url, variables, districts, **extra):
    # all districts in one call, then convert to long format
    params = {
        "latitude": ",".join(d["latitude"] for d in districts),
        "longitude": ",".join(d["longitude"] for d in districts),
        "hourly": ",".join(variables),
        "timezone": TZ,
    }
    params.update(extra)

    rows = []
    res = get_json(url, params)
    for d, loc in zip(districts, res):
        hourly = loc.get("hourly", {})
        times = hourly.get("time", [])
        for v in variables:
            vals = hourly.get(v, [])
            for t, val in zip(times, vals):
                rows.append({"district": d["district"], "ts": t, "variable": v, "value": val})
    return rows
