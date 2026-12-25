
    

    create  table
      "ev_mobility"."main"."mart_ev_expansion_priority__dbt_tmp"
  
    
    as (
      SELECT
    state_code,
    state_name,
    primary_metro,
    level2_stations,
    dc_fast_ports,
    total_charging_ports,
    registered_evs_k,
    avg_daily_ev_trips,
    evs_per_dc_fast_port,
    daily_trips_per_dc_fast_port,
    ROUND(
        (evs_per_dc_fast_port / NULLIF(MAX(evs_per_dc_fast_port) OVER (), 0)) * 60.0
        + (daily_trips_per_dc_fast_port / NULLIF(MAX(daily_trips_per_dc_fast_port) OVER (), 0)) * 40.0,
        1
    ) AS expansion_priority_score,
    data_source
FROM "ev_mobility"."main"."int_ev_metro_density"
ORDER BY expansion_priority_score DESC
    );
    
  