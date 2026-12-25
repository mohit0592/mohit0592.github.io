
  
  create view "ev_mobility"."main"."stg_weather_daily__dbt_tmp" as (
    SELECT
    CAST(weather_date AS DATE) AS weather_date,
    CAST(avg_temp_f AS DOUBLE) AS avg_temp_f,
    CAST(precip_inches AS DOUBLE) AS precip_inches,
    CAST(is_extreme_weather AS INTEGER) AS is_extreme_weather
FROM read_csv_auto('../data/raw/weather_daily.csv', header=true)
  );
