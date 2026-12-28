# Rajasthan Air & Heat Watch

An automated daily data pipeline that tracks **air quality and heat stress across all 33 districts of
Rajasthan**, converts raw pollutant readings into **India's official CPCB National AQI**, and flags
smog and heatwave days, with no API key, no paid cloud, and data-quality checks on every run.

> **Key findings (Jan 2024 to Dec 2026, 865,656 district-hours):**
> - **Sri Ganganagar is Rajasthan's winter smog capital:** average India AQI **237** in Nov to Jan, with **186 Poor-or-worse days**, ahead of Bharatpur (221) and Dholpur (214).
> - **Bikaner logged the most heatwave days (14)**, followed by Kota (12) and Dholpur (11); the hottest reading was **48.3 °C in Jodhpur on 27 May 2024**.
> - On **27 Dec 2026**, Sri Ganganagar hit India AQI **369 (Very Poor)** and Hanumangarh **345**.

## Why this project

- Rajasthan swings from **45 °C+ heatwaves in May** to **"Very Poor" winter smog** in the north.
- Public dashboards show one city at a time. This pipeline compares **all 33 districts, every hour, for years**.

## Architecture

```
Open-Meteo APIs (weather + CAMS air quality, free, no key)
        │   src/ingest.py   · GitHub Actions cron, 7:00 AM IST daily
        │   src/backfill.py · one-time history load (2024 → today)
        ▼
BRONZE  data/bronze/*.ndjson.gz        raw long rows, append-only, never edited
        │   sql/silver.sql  (DuckDB)
        ▼
SILVER  data/silver/hourly.parquet     1 row per district-hour, typed, de-duplicated
        │   sql/gold.sql    (DuckDB)
        ▼
GOLD    data/gold/gold_daily       daily summary + India AQI + heat level
        data/gold/gold_alerts      district-days with Poor+ air or a heatwave
        data/gold/gold_monthly     monthly trend per district (Power BI)
        │
        ▼
QUALITY src/quality.py  → fails the run on bad data, logs to data/run_log.csv
```

## What's in gold

| Table | Grain | Key columns |
|---|---|---|
| `gold_daily` | district × day | temp max/min, feels-like, PM2.5/PM10 24-h, **india_aqi**, aqi_category, heat_level |
| `gold_alerts` | district × day | alert_type: Air / Heat / Air + Heat |
| `gold_monthly` | district × month | avg AQI, poor-air days, hottest temp, heatwave days |

**India AQI** uses CPCB breakpoints (sub-index = linear interpolation per band; AQI = max of the PM2.5
and PM10 sub-indices). **Heat level** is IMD-style, simplified to absolute max-temperature thresholds
(≥40 Hot, ≥45 Heatwave, ≥47 Severe).

## Data-quality gate

No duplicate district-hours · temperature −10..55 °C · humidity 0..100 % · PM ≥ 0 ·
PM2.5 ≤ PM10 · all 33 districts present for yesterday. Any failure fails the GitHub Action.

## Run it

```bash
pip install -r requirements.txt
python src/backfill.py 2024-01-01 2026-12-27   # one-time history (~a few minutes)
python src/ingest.py                           # today's snapshot
python src/build.py                            # bronze → silver → gold
python src/quality.py                          # quality gate
```

Daily automation: push to GitHub, then Actions → *daily-air-heat-snapshot* → **Run workflow**.
No secrets needed.

## Data source and honesty note

Weather and air quality come from [Open-Meteo](https://open-meteo.com) (CAMS global air-quality model and
ERA5/forecast weather models), licensed CC BY 4.0. Values are **modelled estimates at district
headquarters**, not CPCB ground-station readings, so use them for trends and comparisons, not
compliance.

## Tech

Python · DuckDB · SQL (window functions, QUALIFY, FILTER pivots) · Parquet · GitHub Actions ·
medallion architecture · data-quality testing

## Data-quality note

The CAMS model occasionally reports PM2.5 above PM10, which is physically impossible (PM10 includes PM2.5).
Silver caps PM2.5 at PM10 and keeps a `pm25_capped` flag so every fix is auditable; the quality gate then
enforces PM2.5 <= PM10 strictly. Across the full history this touched **1 of 865,656 rows**.

## Live map (Streamlit)

`app.py` shows today's India AQI / heat level for every district on a map, with a date picker and a 90-day trend per district.

```
pip install -r requirements.txt
streamlit run app.py
```

Deployed free on Streamlit Community Cloud: https://rajasthan-air-heat-watch-qjbjgbxmoujodmzyu6tsbb.streamlit.app/
