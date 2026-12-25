
  
  create view "ev_mobility"."main"."stg_mobility_trips__dbt_tmp" as (
    SELECT
    CAST(trip_hour AS TIMESTAMP) AS trip_hour,
    CAST(trip_date AS DATE) AS trip_date,
    CAST(hour_of_day AS INTEGER) AS hour_of_day,
    CAST(day_of_week AS INTEGER) AS day_of_week,
    CAST(is_weekend AS INTEGER) AS is_weekend,
    CAST(trip_count AS INTEGER) AS trip_count,
    CAST(ev_kwh_demand AS DOUBLE) AS ev_kwh_demand,
    CAST(avg_trip_miles AS DOUBLE) AS avg_trip_miles
FROM read_csv_auto('../data/raw/mobility_trips.csv', header=true)
  );
