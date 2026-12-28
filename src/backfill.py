"""One-time history load: hourly weather + air quality for every district.

Usage: python src/backfill.py 2024-01-01 2026-12-26
Runs in ~90-day chunks to stay polite to the free API.
"""
from __future__ import annotations

import gzip
import json
import sys
import time
from datetime import date, datetime, timedelta, timezone

from common import AIR_URL, AIR_VARS, BRONZE, WEATHER_ARCHIVE_URL, WEATHER_VARS, fetch_long, load_districts

CHUNK_DAYS = 90


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: python src/backfill.py START_DATE END_DATE   (YYYY-MM-DD)")
    start, end = date.fromisoformat(sys.argv[1]), date.fromisoformat(sys.argv[2])
    districts = load_districts()
    BRONZE.mkdir(parents=True, exist_ok=True)
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")

    cur = start
    while cur <= end:
        stop = min(cur + timedelta(days=CHUNK_DAYS - 1), end)
        span = {"start_date": cur.isoformat(), "end_date": stop.isoformat()}
        rows = fetch_long(WEATHER_ARCHIVE_URL, WEATHER_VARS, districts, **span)
        rows += fetch_long(AIR_URL, AIR_VARS, districts, **span)
        out = BRONZE / f"backfill_{cur}_{stop}.ndjson.gz"
        with gzip.open(out, "wt", encoding="utf-8") as fh:
            for r in rows:
                r["fetched_at"] = fetched_at
                r["source"] = "backfill"
                fh.write(json.dumps(r) + "\n")
        print(f"  {cur} -> {stop}: {len(rows):,} rows")
        cur = stop + timedelta(days=1)
        time.sleep(3)


if __name__ == "__main__":
    main()
