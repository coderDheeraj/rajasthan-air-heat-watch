"""Bronze -> silver -> gold with DuckDB. Writes Parquet + CSV for Power BI."""
from __future__ import annotations

import duckdb

from common import BRONZE, GOLD, ROOT, SILVER


def main() -> None:
    if not list(BRONZE.glob("*.ndjson.gz")):
        raise SystemExit("No bronze files yet. Run src/ingest.py (or src/backfill.py) first.")
    SILVER.mkdir(parents=True, exist_ok=True)
    GOLD.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"))
    con.execute((ROOT / "sql" / "silver.sql").read_text().replace("{bronze}", BRONZE.as_posix()))
    con.execute(f"COPY silver_hourly TO '{SILVER / 'hourly.parquet'}' (FORMAT parquet)")
    con.execute((ROOT / "sql" / "gold.sql").read_text())
    for t in ("gold_daily", "gold_alerts", "gold_monthly"):
        con.execute(f"COPY {t} TO '{GOLD / (t + '.parquet')}' (FORMAT parquet)")
        con.execute(f"COPY {t} TO '{GOLD / (t + '.csv')}' (HEADER)")
        n = con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
        print(f"  {t}: {n:,} rows")
    n = con.execute("SELECT count(*) FROM silver_hourly").fetchone()[0]
    print(f"  silver_hourly: {n:,} rows")
    con.close()


if __name__ == "__main__":
    main()
