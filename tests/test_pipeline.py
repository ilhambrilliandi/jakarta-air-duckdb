"""Data quality tests. Run the pipeline first: uv run python pipeline.py --start ... --end ..."""
import duckdb
import pytest

con = duckdb.connect("jakarta_air.duckdb", read_only=True)


def one(sql):
    return con.execute(sql).fetchone()[0]


def test_silver_has_data():
    assert one("SELECT count(*) FROM silver_pm25") > 0


def test_silver_has_no_missing_markers_or_negatives():
    assert one("SELECT count(*) FROM silver_pm25 WHERE pm25_ugm3 < 0 OR pm25_ugm3 > 1000") == 0


def test_silver_has_no_off_scale_ceiling_readings():
    assert one("SELECT count(*) FROM silver_pm25 WHERE pm25_ugm3 >= 985") == 0


def test_silver_has_one_row_per_station_hour():
    assert one("SELECT count(*) - count(DISTINCT (location_id, ts)) FROM silver_pm25") == 0


def test_silver_is_not_larger_than_bronze():
    assert one("SELECT count(*) FROM silver_pm25") <= one("SELECT count(*) FROM bronze_readings")


def test_gold_days_have_enough_hours():
    assert one("SELECT count(*) FROM gold_daily_pm25 WHERE hours_with_data < 18") == 0


def test_gold_hourly_profile_covers_valid_hours_only():
    assert one("SELECT count(*) FROM gold_hourly_profile WHERE hour_of_day NOT BETWEEN 0 AND 23") == 0


def test_gold_daily_is_not_empty():
    # True for the sample windows in the README and CI; a very short or empty window can fail this.
    assert one("SELECT count(*) FROM gold_daily_pm25") > 0
