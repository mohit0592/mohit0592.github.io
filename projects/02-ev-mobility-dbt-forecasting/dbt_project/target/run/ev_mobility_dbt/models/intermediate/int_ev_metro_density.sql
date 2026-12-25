
  
  create view "ev_mobility"."main"."int_ev_metro_density__dbt_tmp" as (
    SELECT
    state_code,
    state_name,
    primary_metro,
    level2_stations,
    dc_fast_ports,
    (level2_stations + dc_fast_ports) AS total_charging_ports,
    registered_evs_k,
    avg_daily_ev_trips,
    ROUND(CASE
        WHEN dc_fast_ports IS NULL OR dc_fast_ports = 0 THEN 0.0
        ELSE CAST(registered_evs_k * 1000.0 AS DOUBLE) / CAST(dc_fast_ports AS DOUBLE)
    END, 1) AS evs_per_dc_fast_port,
    ROUND(CASE
        WHEN dc_fast_ports IS NULL OR dc_fast_ports = 0 THEN 0.0
        ELSE CAST(avg_daily_ev_trips AS DOUBLE) / CAST(dc_fast_ports AS DOUBLE)
    END, 2) AS daily_trips_per_dc_fast_port,
    data_source
FROM "ev_mobility"."main"."stg_ev_stations"
  );
