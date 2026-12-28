-- daily summary per district + india aqi (cpcb) + heat level
create or replace table gold_daily as
with d as (
    select district, day,
        count(*) as hours,
        max(temp_c) as temp_max_c,
        min(temp_c) as temp_min_c,
        max(feels_like_c) as feels_like_max_c,
        avg(humidity_pct) as humidity_avg_pct,
        avg(pm2_5) as pm25_24h,
        avg(pm10) as pm10_24h,
        max(us_aqi) as us_aqi_max,
        count(*) filter (where us_aqi > 150) as hours_unhealthy
    from silver_hourly
    group by district, day
),
sub as (
    -- cpcb sub index, breakpoints from cpcb naqi table
    select *,
        case when pm25_24h is null then null
            when pm25_24h <= 30 then pm25_24h * 50 / 30
            when pm25_24h <= 60 then 50 + (pm25_24h - 30) * 50 / 30
            when pm25_24h <= 90 then 100 + (pm25_24h - 60) * 100 / 30
            when pm25_24h <= 120 then 200 + (pm25_24h - 90) * 100 / 30
            when pm25_24h <= 250 then 300 + (pm25_24h - 120) * 100 / 130
            else least(500, 400 + (pm25_24h - 250) * 100 / 130) end as si_pm25,
        case when pm10_24h is null then null
            when pm10_24h <= 100 then pm10_24h
            when pm10_24h <= 250 then 100 + (pm10_24h - 100) * 100 / 150
            when pm10_24h <= 350 then 200 + (pm10_24h - 250) * 100 / 100
            when pm10_24h <= 430 then 300 + (pm10_24h - 350) * 100 / 80
            else least(500, 400 + (pm10_24h - 430) * 100 / 80) end as si_pm10
    from d
),
a as (
    select *, greatest(coalesce(si_pm25, 0), coalesce(si_pm10, 0)) as aqi from sub
)
select district, day, hours,
    round(temp_max_c, 1) as temp_max_c,
    round(temp_min_c, 1) as temp_min_c,
    round(feels_like_max_c, 1) as feels_like_max_c,
    round(humidity_avg_pct, 0) as humidity_avg_pct,
    round(pm25_24h, 1) as pm25_24h,
    round(pm10_24h, 1) as pm10_24h,
    us_aqi_max, hours_unhealthy,
    round(aqi, 0) as india_aqi,
    case when aqi <= 50 then 'Good'
        when aqi <= 100 then 'Satisfactory'
        when aqi <= 200 then 'Moderate'
        when aqi <= 300 then 'Poor'
        when aqi <= 400 then 'Very Poor'
        else 'Severe' end as aqi_category,
    -- simple temp based levels (not exact imd rules)
    case when temp_max_c >= 47 then 'Severe heatwave'
        when temp_max_c >= 45 then 'Heatwave'
        when temp_max_c >= 40 then 'Hot'
        when temp_min_c <= 4 then 'Cold'
        else 'Normal' end as heat_level
from a
where hours >= 20; -- skip incomplete days

-- alerts table
create or replace table gold_alerts as
select day, district, india_aqi, aqi_category, temp_max_c, heat_level,
    case when aqi_category in ('Poor', 'Very Poor', 'Severe') and heat_level in ('Heatwave', 'Severe heatwave') then 'Air + Heat'
        when aqi_category in ('Poor', 'Very Poor', 'Severe') then 'Air'
        else 'Heat' end as alert_type
from gold_daily
where aqi_category in ('Poor', 'Very Poor', 'Severe')
    or heat_level in ('Heatwave', 'Severe heatwave');

-- monthly per district (used in power bi)
create or replace table gold_monthly as
select district, date_trunc('month', day) as month,
    round(avg(india_aqi), 0) as avg_india_aqi,
    count(*) filter (where aqi_category in ('Poor', 'Very Poor', 'Severe')) as poor_air_days,
    round(max(temp_max_c), 1) as hottest_c,
    count(*) filter (where heat_level in ('Heatwave', 'Severe heatwave')) as heatwave_days
from gold_daily
group by district, month;
