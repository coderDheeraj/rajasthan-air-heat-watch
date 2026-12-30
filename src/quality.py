# data quality checks - if anything fails the script exits with 1 so github action also fails
import csv
import sys
from datetime import datetime, timezone

import duckdb

from common import DATA, SILVER, load_districts

checks = {
    "no duplicate district-hours": "select count(*) - count(distinct (district, ts)) from s",
    "temperature in -10..55 C": "select count(*) from s where temp_c not between -10 and 55",
    "humidity in 0..100 %": "select count(*) from s where humidity_pct not between 0 and 100",
    "PM values non-negative": "select count(*) from s where pm2_5 < 0 or pm10 < 0",
    "PM2.5 <= PM10 after capping": "select count(*) from s where pm2_5 > pm10",
}


def main():
    con = duckdb.connect()
    con.execute(f"create view s as select * from '{SILVER / 'hourly.parquet'}'")

    failed = 0
    for name, q in checks.items():
        bad = con.execute(q).fetchone()[0]
        if bad == 0:
            print("[PASS]", name)
        else:
            print("[FAIL]", name, f"({bad} rows)")
            failed += 1

    # just for info, not a failure
    capped = con.execute("select count(*) from s where pm25_capped").fetchone()[0]
    print("[INFO] pm2.5 rows capped in silver:", capped)

    # yesterday should have all districts
    total = len(load_districts())
    day, n = con.execute(
        "select max(day), count(distinct district) from s where day = (select max(day) - 1 from s)"
    ).fetchone()
    if n == total:
        print("[PASS] all", total, "districts present for", day)
    else:
        print("[FAIL] only", n, "of", total, "districts for", day)
        failed += 1

    rows = con.execute("select count(*) from s").fetchone()[0]

    # save run history
    log_file = DATA / "run_log.csv"
    first_time = not log_file.exists()
    with open(log_file, "a", newline="") as f:
        w = csv.writer(f)
        if first_time:
            w.writerow(["run_at_utc", "silver_rows", "checks_failed", "status"])
        status = "PASS" if failed == 0 else "FAIL"
        w.writerow([datetime.now(timezone.utc).isoformat(timespec="seconds"), rows, failed, status])

    if failed:
        print(failed, "check(s) failed -", rows, "rows")
        sys.exit(1)
    print("ALL CHECKS PASSED -", rows, "rows")


if __name__ == "__main__":
    main()
