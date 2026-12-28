# bronze -> silver -> gold using duckdb
import duckdb

from common import BRONZE, GOLD, ROOT, SILVER


def main():
    if not list(BRONZE.glob("*.ndjson.gz")):
        raise SystemExit("no bronze data, run ingest.py or backfill.py first")
    SILVER.mkdir(parents=True, exist_ok=True)
    GOLD.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"))

    silver_sql = open(ROOT / "sql" / "silver.sql").read().replace("{bronze}", BRONZE.as_posix())
    con.execute(silver_sql)
    con.execute(f"copy silver_hourly to '{SILVER / 'hourly.parquet'}' (format parquet)")

    con.execute(open(ROOT / "sql" / "gold.sql").read())
    for t in ["gold_daily", "gold_alerts", "gold_monthly"]:
        con.execute(f"copy {t} to '{GOLD / (t + '.parquet')}' (format parquet)")
        con.execute(f"copy {t} to '{GOLD / (t + '.csv')}' (header)")  # csv for power bi
        cnt = con.execute(f"select count(*) from {t}").fetchone()[0]
        print(t, ":", cnt, "rows")

    cnt = con.execute("select count(*) from silver_hourly").fetchone()[0]
    print("silver_hourly :", cnt, "rows")
    con.close()


if __name__ == "__main__":
    main()
