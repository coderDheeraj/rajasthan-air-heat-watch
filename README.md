# Rajasthan Air & Heat Watch

Daily data pipeline that tracks air quality and heat for all 33 districts of Rajasthan. It pulls hourly weather and PM2.5/PM10 data, converts it to India's CPCB AQI, and flags poor-air and heatwave days. Runs every morning at 7 AM IST on GitHub Actions.

- Live map: https://rajasthan-air-heat-watch-qjbjgbxmoujodmzyu6tsbb.streamlit.app/
- Power BI report on this data: https://github.com/coderDheeraj/rajasthan-air-heat-powerbi

![Rajasthan Air & Heat Watch map](docs/map-preview.png)

## Some findings (Jan 2024 - Dec 2026)

- Sri Ganganagar has the worst winter air. Average AQI in Nov-Jan is 237, with 187 days Poor or worse. Bharatpur and Dholpur come next.
- Bikaner had the most heatwave days (14), then Kota (12) and Dholpur (11).
- Hottest day in the data was 48.3 °C in Jodhpur on 27 May 2024.
- On 27 Dec 2026 Sri Ganganagar reached AQI 369 (Very Poor) and Hanumangarh 345.

## How it works

```
Open-Meteo API (weather + CAMS air quality)
   -> bronze   data/bronze/*.ndjson.gz     raw rows, append only
   -> silver   data/silver/hourly.parquet  one row per district-hour, deduped
   -> gold     gold_daily, gold_alerts, gold_monthly
   -> quality  src/quality.py, results in data/run_log.csv
```

`ingest.py` fetches the last 2 days + today for every district in one API call. `backfill.py` was used once to load history from 2024. The bronze -> silver -> gold steps are plain SQL in DuckDB (`sql/`). If the same hour shows up in two files, silver keeps the latest fetch.

After each run the workflow also rebuilds the Power BI model and pushes it to the report repo (needs a `POWERBI_REPO_TOKEN` secret with write access to that repo).

## AQI and heat levels

India AQI uses the CPCB breakpoints for PM2.5 and PM10 (24h average). Each pollutant gets a sub-index by linear interpolation inside its band, and the AQI is the higher of the two.

Heat level is a simplified version of IMD's rules, based only on max temperature: 40+ Hot, 45+ Heatwave, 47+ Severe heatwave.

## Quality checks

Every run checks for duplicate district-hours, temperature between -10 and 55 °C, humidity 0-100 %, no negative PM values, PM2.5 values that do not exceed PM10 after silver-level capping, and that all 33 districts are there for yesterday. If any check fails, the Action fails.

The CAMS model sometimes gives PM2.5 higher than PM10, which can't happen in reality. Silver caps it at PM10 and sets a `pm25_capped` flag. So far this happened in 1 row out of 865,656.

## Run locally

```
pip install -r requirements.txt
python src/backfill.py 2024-01-01 2026-12-27
python src/ingest.py
python src/build.py
python src/quality.py
streamlit run app.py
```

## Data

Weather and air quality from [Open-Meteo](https://open-meteo.com) (CC BY 4.0). Air quality values are CAMS model estimates at district HQs, not CPCB station readings, so they're good for trends and comparing districts, not for official use.

Python, DuckDB, SQL, Parquet, Streamlit, GitHub Actions
