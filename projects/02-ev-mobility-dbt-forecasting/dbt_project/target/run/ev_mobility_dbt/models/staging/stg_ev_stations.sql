
  
  create view "ev_mobility"."main"."stg_ev_stations__dbt_tmp" as (
    SELECT
    state_code,
    state_name,
    primary_metro,
    CAST(level2_stations AS INTEGER) AS level2_stations,
    CAST(dc_fast_ports AS INTEGER) AS dc_fast_ports,
    CAST(registered_evs_k AS DOUBLE) AS registered_evs_k,
    CAST(avg_daily_ev_trips AS INTEGER) AS avg_daily_ev_trips,
    data_source
FROM read_csv_auto('../data/raw/ev_stations.csv', header=true)
  );
