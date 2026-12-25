
  
  create view "ev_mobility"."main"."int_hourly_mobility_weather__dbt_tmp" as (
    SELECT
    m.trip_hour,
    m.trip_date,
    m.hour_of_day,
    m.day_of_week,
    m.is_weekend,
    m.trip_count,
    m.ev_kwh_demand,
    m.avg_trip_miles,
    w.avg_temp_f,
    w.precip_inches,
    w.is_extreme_weather
FROM "ev_mobility"."main"."stg_mobility_trips" m
LEFT JOIN "ev_mobility"."main"."stg_weather_daily" w
    ON m.trip_date = w.weather_date
  );
