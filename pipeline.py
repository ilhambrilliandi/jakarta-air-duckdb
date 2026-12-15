"""Jakarta air quality pipeline: OpenAQ public archive -> DuckDB (bronze, silver, gold)."""
import argparse
import re
import urllib.request
from datetime import date, datetime
from pathlib import Path

import duckdb

BUCKET = "https://openaq-data-archive.s3.amazonaws.com"
STATIONS = {8637: "Jakarta Central", 8320: "Jakarta South"}  # US Embassy monitors via AirNow
SQL_DIR = Path(__file__).parent / "sql"


def list_files(station: int, start: date, end: date) -> list[str]:
    """Ask the S3 archive which daily files exist (a few days are missing)."""
    urls = []
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        prefix = f"records/csv.gz/locationid={station}/year={y}/month={m:02d}/"
        with urllib.request.urlopen(f"{BUCKET}/?list-type=2&prefix={prefix}&max-keys=1000") as r:
            keys = re.findall(r"<Key>([^<]+)</Key>", r.read().decode())
        for k in keys:
            day = datetime.strptime(re.search(r"-(\d{8})\.csv\.gz$", k).group(1), "%Y%m%d").date()
            if start <= day <= end:
                urls.append(f"{BUCKET}/{k}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return urls


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--start", type=date.fromisoformat, required=True)
    p.add_argument("--end", type=date.fromisoformat, required=True)
    p.add_argument("--db", default="jakarta_air.duckdb")
    a = p.parse_args()

    urls = [u for s in STATIONS for u in list_files(s, a.start, a.end)]
    print(f"{len(urls)} daily files to load")

    con = duckdb.connect(a.db)
    con.execute("INSTALL httpfs; LOAD httpfs;")
    # Bronze: raw data exactly as downloaded, nothing cleaned.
    # Loaded in batches of 30 files: opening hundreds of web files at once runs out of memory.
    con.execute(
        "CREATE OR REPLACE TABLE bronze_readings (location_id BIGINT, location VARCHAR, "
        "datetime TIMESTAMPTZ, parameter VARCHAR, units VARCHAR, value DOUBLE)"
    )
    for i in range(0, len(urls), 30):
        con.execute(
            "INSERT INTO bronze_readings SELECT location_id, location, datetime, parameter, units, value "
            "FROM read_csv(?, union_by_name=true)",
            [urls[i : i + 30]],
        )
    # Station names change inside the raw data, so keep one trusted name per station ID.
    con.execute("CREATE OR REPLACE TABLE dim_station (location_id BIGINT, station VARCHAR)")
    con.executemany("INSERT INTO dim_station VALUES (?, ?)", list(STATIONS.items()))
    for f in ("02_silver.sql", "03_gold.sql"):
        con.execute((SQL_DIR / f).read_text())
    for t in ("bronze_readings", "silver_pm25", "gold_daily_pm25", "gold_hourly_profile", "gold_coverage"):
        print(f"{t}: {con.execute(f'SELECT count(*) FROM {t}').fetchone()[0]} rows")


if __name__ == "__main__":
    main()
