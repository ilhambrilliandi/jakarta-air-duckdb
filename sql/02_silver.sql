-- Silver: cleaned PM2.5 readings. One row per station and hour.
-- Cleaning rules: keep pm25 only, drop -999 "no reading" markers and impossible values,
-- drop 985.0 (the Central monitor's off-scale ceiling: 453 identical hours, 2017-2024, not measurements),
-- use one trusted station name per ID (raw names change over time),
-- convert to Jakarta time (WIB, UTC+7), drop duplicate station-hours.
CREATE OR REPLACE TABLE silver_pm25 AS
SELECT DISTINCT ON (location_id, ts)
    location_id,
    d.station,
    datetime AT TIME ZONE 'Asia/Jakarta' AS ts,
    value AS pm25_ugm3
FROM bronze_readings b
JOIN dim_station d USING (location_id)
WHERE parameter = 'pm25'
  AND value >= 0
  AND value < 985
ORDER BY location_id, ts;
