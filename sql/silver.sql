-- silver: one row per district per hour
-- if same hour comes in multiple files we keep the latest one
create or replace table silver_hourly as
with raw as (
    select district, cast(ts as timestamp) as ts, variable,
        cast(value as double) as value, fetched_at
    from read_json_auto('{bronze}/*.ndjson.gz', format = 'newline_delimited')
    where value is not null
),
latest as (
    select * from raw
    qualify row_number() over (partition by district, ts, variable order by fetched_at desc) = 1
),
wide as (
    select district, ts, cast(ts as date) as day,
        max(value) filter (where variable = 'temperature_2m') as temp_c,
        max(value) filter (where variable = 'relative_humidity_2m') as humidity_pct,
        max(value) filter (where variable = 'apparent_temperature') as feels_like_c,
        max(value) filter (where variable = 'wind_speed_10m') as wind_kmh,
        max(value) filter (where variable = 'pm2_5') as pm2_5,
        max(value) filter (where variable = 'pm10') as pm10,
        max(value) filter (where variable = 'us_aqi') as us_aqi,
        max(value) filter (where variable = 'nitrogen_dioxide') as no2,
        max(value) filter (where variable = 'ozone') as o3
    from latest
    group by district, ts
)
-- found 1 row where pm2.5 > pm10 which is not possible, so capping it and keeping a flag
select * replace (case when pm2_5 > pm10 then pm10 else pm2_5 end as pm2_5),
    coalesce(pm2_5 > pm10, false) as pm25_capped
from wide;
