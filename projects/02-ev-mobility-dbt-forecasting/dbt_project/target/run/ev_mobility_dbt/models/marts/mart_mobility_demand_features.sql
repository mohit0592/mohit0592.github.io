
    

    create  table
      "ev_mobility"."main"."mart_mobility_demand_features__dbt_tmp"
  
    
    as (
      SELECT
    trip_hour,
    trip_date,
    hour_of_day,
    day_of_week,
    is_weekend,
    trip_count,
    ev_kwh_demand,
    avg_trip_miles,
    avg_temp_f,
    precip_inches,
    is_extreme_weather,
    LAG(trip_count, 1) OVER (ORDER BY trip_hour) AS lag_1h_trips,
    LAG(trip_count, 24) OVER (ORDER BY trip_hour) AS lag_24h_trips,
    LAG(trip_count, 168) OVER (ORDER BY trip_hour) AS lag_168h_trips,
    AVG(trip_count) OVER (ORDER BY trip_hour ROWS BETWEEN 24 PRECEDING AND 1 PRECEDING) AS rolling_24h_avg_trips
FROM "ev_mobility"."main"."int_hourly_mobility_weather"
ORDER BY trip_hour
    );
    
  