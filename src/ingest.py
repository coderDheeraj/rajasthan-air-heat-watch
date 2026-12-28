"""Daily run: snapshot the last 2 days + today of hourly weather and air quality
for every Rajasthan district into the bronze layer (append-only)."""
from __future__ import annotations

import gzip
import json
from datetime import datetime, timezone

from common import AIR_URL, AIR_VARS, BRONZE, FORECAST_URL, WEATHER_VARS, fetch_long, load_districts


def main() -> None:
    districts = load_districts()
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    rows = fetch_long(FORECAST_URL, WEATHER_VARS, districts, past_days=2, forecast_days=1)
    rows += fetch_long(AIR_URL, AIR_VARS, districts, past_days=2, forecast_days=1)
    if not rows:
        raise SystemExit("No rows returned; refusing to write an empty snapshot.")

    BRONZE.mkdir(parents=True, exist_ok=True)
    out = BRONZE / f"daily_{fetched_at}.ndjson.gz"
    with gzip.open(out, "wt", encoding="utf-8") as fh:
        for r in rows:
            r["fetched_at"] = fetched_at
            r["source"] = "daily"
            fh.write(json.dumps(r) + "\n")
    print(f"wrote {len(rows):,} rows for {len(districts)} districts -> {out.name}")


if __name__ == "__main__":
    main()
