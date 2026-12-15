-- Gold: daily PM2.5 per station. A day needs at least 18 of 24 hours to count.
CREATE OR REPLACE TABLE gold_daily_pm25 AS
SELECT
    location_id,
    station,
    CAST(ts AS DATE) AS day,
    round(avg(pm25_ugm3), 1) AS avg_pm25,
    count(*) AS hours_with_data,
    avg_pm25 > 15 AS above_who_limit   -- WHO 2021 24-hour guideline: 15 µg/m³
FROM silver_pm25
GROUP BY location_id, station, day
HAVING count(*) >= 18;

-- Gold: which hours of the day are dirtiest (average over the whole period).
CREATE OR REPLACE TABLE gold_hourly_profile AS
SELECT
    station,
    hour(ts) AS hour_of_day,
    round(avg(pm25_ugm3), 1) AS avg_pm25
FROM silver_pm25
GROUP BY station, hour_of_day;

-- Gold: how complete is the data? Valid PM2.5 hours per station and month (max ~720).
-- Raw data is full of -999 "no reading" markers, so always read results next to this table.
CREATE OR REPLACE TABLE gold_coverage AS
SELECT
    station,
    month,
    count(*) AS valid_hours,
    round(100.0 * count(*) / (24 * day(last_day(month))), 0) AS pct_of_month
FROM (SELECT station, date_trunc('month', ts)::DATE AS month FROM silver_pm25)
GROUP BY station, month;
