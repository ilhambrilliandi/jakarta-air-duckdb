# Jakarta air quality with DuckDB

A small data pipeline that turns raw public air-quality files into clean tables and answers.
It reads the [OpenAQ open data archive](https://openaq.org) (no API key needed), cleans it with SQL,
and stores everything in one DuckDB file.

I built it to learn data engineering basics: **ingest → clean → model → test → automate**.

## The data

Two US Embassy PM2.5 monitors in Jakarta, published via AirNow on OpenAQ:

| ID | Station |
|---|---|
| 8637 | Jakarta Central |
| 8320 | Jakarta South |

Raw files are one gzip CSV per station per day, read straight from S3 over HTTPS.

## Layers

| Layer | Table | What it holds |
|---|---|---|
| Bronze | `bronze_readings` | Raw rows exactly as downloaded |
| Silver | `silver_pm25` | PM2.5 only, `-999` "no reading" markers removed, Jakarta time, one row per station-hour |
| Gold | `gold_daily_pm25` | Daily average per station (day needs 18+ valid hours) and whether it beats the WHO 15 µg/m³ limit |
| Gold | `gold_hourly_profile` | Average PM2.5 by hour of day |
| Gold | `gold_coverage` | Valid hours per station and month, so you can see how much to trust the numbers |

## Run it

```bash
uv sync
uv run python pipeline.py --start 2023-01-01 --end 2023-12-31   # about 80 seconds
uv run pytest
duckdb jakarta_air.duckdb "SELECT * FROM gold_daily_pm25 ORDER BY day LIMIT 10"
```

## Results for 2023

| Station | Days counted | Mean PM2.5 | Days above WHO limit |
|---|---|---|---|
| Jakarta Central | 49 | 49.2 µg/m³ | 100% |
| Jakarta South | 112 | 44.2 µg/m³ | 98% |

On the days with enough data, Jakarta's air was above the WHO daily guideline almost every time.

**Read with care:** only about a quarter to a third of hours have a valid reading (see `gold_coverage`),
so these numbers describe the days that were measured, not the whole year.

## What I learned

- Real data is messy. Most readings are `-999`, which means "no reading", not a measurement.
  Averaging them in would have made the air look clean.
- The same station ID shows up under different names over time, so I keep one trusted name per ID.
- Opening hundreds of web files in one query ran DuckDB out of memory. Loading in batches of 30 fixed it.
- Tests check the rules the cleaning step promises (no negatives, no duplicate hours, no short days).

## Next ideas

dbt models, a daily scheduled load, Parquet export, a small chart page.
