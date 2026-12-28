# one time script to load old data
# python src/backfill.py 2024-01-01 2026-12-27
import gzip
import json
import sys
import time
from datetime import date, datetime, timedelta, timezone

from common import BRONZE, air_url, air_vars, archive_url, fetch_long, load_districts, weather_vars

CHUNK = 90  # days per request, bigger chunks were failing sometimes


def main():
    if len(sys.argv) < 3:
        print("usage: python src/backfill.py start_date end_date")
        sys.exit(1)

    start = date.fromisoformat(sys.argv[1])
    end = date.fromisoformat(sys.argv[2])
    districts = load_districts()
    BRONZE.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")

    cur = start
    while cur <= end:
        stop = min(cur + timedelta(days=CHUNK - 1), end)
        rows = fetch_long(archive_url, weather_vars, districts, start_date=str(cur), end_date=str(stop))
        rows = rows + fetch_long(air_url, air_vars, districts, start_date=str(cur), end_date=str(stop))

        out = BRONZE / f"backfill_{cur}_{stop}.ndjson.gz"
        with gzip.open(out, "wt", encoding="utf-8") as f:
            for r in rows:
                r["fetched_at"] = now
                r["source"] = "backfill"
                f.write(json.dumps(r) + "\n")
        print(cur, "to", stop, ":", len(rows), "rows")

        cur = stop + timedelta(days=1)
        time.sleep(3)  # dont spam the api


if __name__ == "__main__":
    main()
