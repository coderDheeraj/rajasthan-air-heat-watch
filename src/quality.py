"""Data-quality gate. Exits non-zero (fails the GitHub Action) if a check fails,
and appends the result to data/run_log.csv so the README can show run history."""
from __future__ import annotations

import csv
import sys
from datetime import datetime, timezone

import duckdb

from common import DATA, SILVER, load_districts

CHECKS = {
    "no duplicate district-hours":
        "SELECT count(*) - count(DISTINCT (district, ts)) FROM s",
    "temperature in -10..55 C":
        "SELECT count(*) FROM s WHERE temp_c NOT BETWEEN -10 AND 55",
    "humidity in 0..100 %":
        "SELECT count(*) FROM s WHERE humidity_pct NOT BETWEEN 0 AND 100",
    "PM values non-negative":
        "SELECT count(*) FROM s WHERE pm2_5 < 0 OR pm10 < 0",
    "PM2.5 <= PM10 (physically required)":
        "SELECT count(*) FROM s WHERE pm2_5 > pm10",
}

# Informational only: how many rows silver had to cap (does not fail the run).
INFO = {
    "PM2.5 rows capped to PM10 in silver":
        "SELECT count(*) FROM s WHERE pm25_capped",
}


def main() -> None:
    con = duckdb.connect()
    con.execute(f"CREATE VIEW s AS SELECT * FROM '{SILVER / 'hourly.parquet'}'")
    failed = 0
    for name, sql in CHECKS.items():
        bad = con.execute(sql).fetchone()[0]
        print(f"  [{'PASS' if bad == 0 else 'FAIL'}] {name}" + (f"  ({bad} rows)" if bad else ""))
        failed += bad > 0

    for name, sql in INFO.items():
        print(f"  [INFO] {name}: {con.execute(sql).fetchone()[0]}")

    expected = len(load_districts())
    latest_day, seen = con.execute(
        "SELECT max(day), count(DISTINCT district) FROM s WHERE day = (SELECT max(day) - 1 FROM s)"
    ).fetchone()
    ok = seen == expected
    print(f"  [{'PASS' if ok else 'FAIL'}] all {expected} districts present for {latest_day}  ({seen} found)")
    failed += not ok

    rows = con.execute("SELECT count(*) FROM s").fetchone()[0]
    log = DATA / "run_log.csv"
    new = not log.exists()
    with open(log, "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["run_at_utc", "silver_rows", "checks_failed", "status"])
        w.writerow([datetime.now(timezone.utc).isoformat(timespec="seconds"), rows, failed,
                    "PASS" if not failed else "FAIL"])
    print(f"{'ALL CHECKS PASSED' if not failed else f'{failed} CHECK(S) FAILED'} — {rows:,} silver rows")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
