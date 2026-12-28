-- Gold 1: daily district summary with India's CPCB National AQI (PM2.5 / PM10, 24-h)
-- and an IMD-style heat level (simplified: absolute max-temperature thresholds).
CREATE OR REPLACE TABLE gold_daily AS
WITH d AS (
    SELECT district, day,
           count(*)                         AS hours,
           max(temp_c)                      AS temp_max_c,
           min(temp_c)                      AS temp_min_c,
           max(feels_like_c)                AS feels_like_max_c,
           avg(humidity_pct)                AS humidity_avg_pct,
           avg(pm2_5)                       AS pm25_24h,
           avg(pm10)                        AS pm10_24h,
           max(us_aqi)                      AS us_aqi_max,
           count(*) FILTER (WHERE us_aqi > 150) AS hours_unhealthy
    FROM silver_hourly
    GROUP BY district, day
),
sub AS (
    SELECT *,
        -- CPCB NAQI sub-index: linear interpolation inside each breakpoint band
        CASE WHEN pm25_24h IS NULL THEN NULL
             WHEN pm25_24h <= 30  THEN pm25_24h * 50 / 30
             WHEN pm25_24h <= 60  THEN 50  + (pm25_24h - 30)  * 50  / 30
             WHEN pm25_24h <= 90  THEN 100 + (pm25_24h - 60)  * 100 / 30
             WHEN pm25_24h <= 120 THEN 200 + (pm25_24h - 90)  * 100 / 30
             WHEN pm25_24h <= 250 THEN 300 + (pm25_24h - 120) * 100 / 130
             ELSE least(500, 400 + (pm25_24h - 250) * 100 / 130) END AS si_pm25,
        CASE WHEN pm10_24h IS NULL THEN NULL
             WHEN pm10_24h <= 100 THEN pm10_24h
             WHEN pm10_24h <= 250 THEN 100 + (pm10_24h - 100) * 100 / 150
             WHEN pm10_24h <= 350 THEN 200 + (pm10_24h - 250) * 100 / 100
             WHEN pm10_24h <= 430 THEN 300 + (pm10_24h - 350) * 100 / 80
             ELSE least(500, 400 + (pm10_24h - 430) * 100 / 80) END AS si_pm10
    FROM d
)
SELECT district, day, hours,
       round(temp_max_c, 1)        AS temp_max_c,
       round(temp_min_c, 1)        AS temp_min_c,
       round(feels_like_max_c, 1)  AS feels_like_max_c,
       round(humidity_avg_pct, 0)  AS humidity_avg_pct,
       round(pm25_24h, 1)          AS pm25_24h,
       round(pm10_24h, 1)          AS pm10_24h,
       us_aqi_max, hours_unhealthy,
       round(greatest(coalesce(si_pm25, 0), coalesce(si_pm10, 0)), 0) AS india_aqi,
       CASE WHEN greatest(coalesce(si_pm25,0), coalesce(si_pm10,0)) <= 50  THEN 'Good'
            WHEN greatest(coalesce(si_pm25,0), coalesce(si_pm10,0)) <= 100 THEN 'Satisfactory'
            WHEN greatest(coalesce(si_pm25,0), coalesce(si_pm10,0)) <= 200 THEN 'Moderate'
            WHEN greatest(coalesce(si_pm25,0), coalesce(si_pm10,0)) <= 300 THEN 'Poor'
            WHEN greatest(coalesce(si_pm25,0), coalesce(si_pm10,0)) <= 400 THEN 'Very Poor'
            ELSE 'Severe' END AS aqi_category,
       CASE WHEN temp_max_c >= 47 THEN 'Severe heatwave'
            WHEN temp_max_c >= 45 THEN 'Heatwave'
            WHEN temp_max_c >= 40 THEN 'Hot'
            WHEN temp_min_c <= 4  THEN 'Cold'
            ELSE 'Normal' END AS heat_level
FROM sub
WHERE hours >= 20;   -- only complete days

-- Gold 2: alerts (one row per district-day that needs attention)
CREATE OR REPLACE TABLE gold_alerts AS
SELECT day, district, india_aqi, aqi_category, temp_max_c, heat_level,
       CASE WHEN aqi_category IN ('Poor','Very Poor','Severe') AND heat_level IN ('Heatwave','Severe heatwave')
                THEN 'Air + Heat'
            WHEN aqi_category IN ('Poor','Very Poor','Severe') THEN 'Air'
            ELSE 'Heat' END AS alert_type
FROM gold_daily
WHERE aqi_category IN ('Poor','Very Poor','Severe')
   OR heat_level IN ('Heatwave','Severe heatwave');

-- Gold 3: monthly district trend for dashboards
CREATE OR REPLACE TABLE gold_monthly AS
SELECT district, date_trunc('month', day) AS month,
       round(avg(india_aqi), 0)                                          AS avg_india_aqi,
       count(*) FILTER (WHERE aqi_category IN ('Poor','Very Poor','Severe')) AS poor_air_days,
       round(max(temp_max_c), 1)                                         AS hottest_c,
       count(*) FILTER (WHERE heat_level IN ('Heatwave','Severe heatwave')) AS heatwave_days
FROM gold_daily
GROUP BY district, month;
