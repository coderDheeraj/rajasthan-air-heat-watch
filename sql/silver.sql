-- Silver: one clean row per district per hour (wide), latest non-null reading wins.
CREATE OR REPLACE TABLE silver_hourly AS
WITH raw AS (
    SELECT district,
           CAST(ts AS TIMESTAMP)        AS ts,
           variable,
           CAST(value AS DOUBLE)        AS value,
           fetched_at
    FROM read_json_auto('{bronze}/*.ndjson.gz', format = 'newline_delimited')
    WHERE value IS NOT NULL
),
latest AS (
    SELECT * FROM raw
    QUALIFY row_number() OVER (PARTITION BY district, ts, variable ORDER BY fetched_at DESC) = 1
),
wide AS (
SELECT district,
       ts,
       CAST(ts AS DATE)                                              AS day,
       max(value) FILTER (WHERE variable = 'temperature_2m')         AS temp_c,
       max(value) FILTER (WHERE variable = 'relative_humidity_2m')   AS humidity_pct,
       max(value) FILTER (WHERE variable = 'apparent_temperature')   AS feels_like_c,
       max(value) FILTER (WHERE variable = 'wind_speed_10m')         AS wind_kmh,
       max(value) FILTER (WHERE variable = 'pm2_5')                  AS pm2_5,
       max(value) FILTER (WHERE variable = 'pm10')                   AS pm10,
       max(value) FILTER (WHERE variable = 'us_aqi')                 AS us_aqi,
       max(value) FILTER (WHERE variable = 'nitrogen_dioxide')       AS no2,
       max(value) FILTER (WHERE variable = 'ozone')                  AS o3
FROM latest
GROUP BY district, ts
)
-- Model output occasionally has PM2.5 a hair above PM10 (physically impossible:
-- PM10 includes PM2.5). Cap it at PM10 and keep a flag so the fix is auditable.
SELECT * REPLACE (CASE WHEN pm2_5 > pm10 THEN pm10 ELSE pm2_5 END AS pm2_5),
       COALESCE(pm2_5 > pm10, FALSE) AS pm25_capped
FROM wide;
