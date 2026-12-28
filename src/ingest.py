# daily job - gets last 2 days + today for all districts and saves to bronze
import gzip
import json
from datetime import datetime, timezone

from common import BRONZE, air_url, air_vars, fetch_long, forecast_url, load_districts, weather_vars


def main():
    districts = load_districts()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")

    rows = fetch_long(forecast_url, weather_vars, districts, past_days=2, forecast_days=1)
    rows = rows + fetch_long(air_url, air_vars, districts, past_days=2, forecast_days=1)
    if len(rows) == 0:
        raise SystemExit("got 0 rows, not saving")

    BRONZE.mkdir(parents=True, exist_ok=True)
    out = BRONZE / ("daily_" + now + ".ndjson.gz")
    with gzip.open(out, "wt", encoding="utf-8") as f:
        for r in rows:
            r["fetched_at"] = now
            r["source"] = "daily"
            f.write(json.dumps(r) + "\n")

    print("saved", len(rows), "rows for", len(districts), "districts ->", out.name)


if __name__ == "__main__":
    main()
