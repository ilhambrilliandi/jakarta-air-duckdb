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
| Silver | `silver_pm25` | PM2.5 only, `-999` "no reading" markers and the 985.0 off-scale ceiling removed, Jakarta time, one row per station-hour |
| Gold | `gold_daily_pm25` | Daily average per station (day needs 18+ valid hours) and whether it beats the WHO 15 µg/m³ limit |
| Gold | `gold_hourly_profile` | Average PM2.5 by hour of day |
| Gold | `gold_coverage` | Valid hours per station and month, so you can see how much to trust the numbers |

## Run it

```bash
uv sync
uv run python pipeline.py --start 2016-11-10 --end 2025-11-05   # whole archive, about 10 minutes
uv run python pipeline.py --start 2023-01-01 --end 2023-12-31   # one year, about 80 seconds
uv run pytest
duckdb jakarta_air.duckdb "SELECT * FROM gold_daily_pm25 ORDER BY day LIMIT 10"
```

## Results, November 2016 to November 2025

On **92% of the 3,637 days that were measured**, PM2.5 was above the WHO 24-hour guideline of 15 µg/m³
(Central 89%, South 94%). May to October is the worst half of the year.
See the [chart page](https://ilhambrilliandi.github.io/jakarta-air-duckdb/) for the monthly picture.

| Year | Central days | Central avg | Above 15 | Hours measured | South days | South avg | Above 15 | Hours measured |
|---|---|---|---|---|---|---|---|---|
| 2016 | 51 | 29.8 | 96% | 14% | 51 | 30.0 | 75% | 14% |
| 2017 | 268 | 30.0 | 91% | 76% | 261 | 32.8 | 91% | 74% |
| 2018 | 256 | 39.5 | 89% | 77% | 231 | 49.0 | 95% | 71% |
| 2019 | 339 | 40.0 | 94% | 94% | 331 | 52.6 | 98% | 92% |
| 2020 | 306 | 33.2 | 89% | 85% | 303 | 41.4 | 92% | 84% |
| 2021 | 314 | 32.6 | 89% | 88% | 201 | 37.0 | 96% | 56% |
| 2022 | 146 | 25.5 | 82% | 40% | 59 | 32.3 | 100% | 18% |
| 2023 | 49 | 45.0 | 100% | 21% | 112 | 44.2 | 98% | 31% |
| 2024 | 9 | 33.9 | 100% | 7% | 75 | 29.1 | 96% | 49% |
| 2025 | 36 | 17.3 | 56% | 10% | 239 | 35.3 | 94% | 66% |

**Read with care:** only 2017 to 2020 have both monitors measuring most hours (70% or more), so compare years only within those.
Other years miss much of the data for one or both monitors, so their averages describe the days that were measured, not the year.
`gold_coverage` has the hours per station and month. Central stops reporting in April 2025.

## What I learned

- One number can hide a broken sensor. Central reported exactly 985.0 µg/m³ for 453 hours (2017 to 2024), the monitor's off-scale ceiling. Left in, it made Central's average about 10 µg/m³ too high, so silver now drops it and a test guards it.
- Real data is messy. Over a quarter of the PM2.5 rows (27%) are `-999`, which means "no reading", not a measurement.
  Averaging them in would have made the air look clean.
- The same station ID shows up under different names over time, so I keep one trusted name per ID.
- Opening hundreds of web files in one query ran DuckDB out of memory. Loading in batches of 30 fixed it.
- Tests check the rules the cleaning step promises (no negatives, no duplicate hours, no short days).

## Next

The [forecast backtest](https://github.com/ilhambrilliandi/jakarta-pm25-forecast) builds on this data. Still open here: dbt models, a daily scheduled load, Parquet export.
