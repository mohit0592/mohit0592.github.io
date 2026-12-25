SELECT
    state_code,
    state_name,
    primary_metro,
    level2_stations,
    dc_fast_ports,
    (level2_stations + dc_fast_ports) AS total_charging_ports,
    registered_evs_k,
    avg_daily_ev_trips,
    ROUND({{ safe_divide('registered_evs_k * 1000.0', 'dc_fast_ports') }}, 1) AS evs_per_dc_fast_port,
    ROUND({{ safe_divide('avg_daily_ev_trips', 'dc_fast_ports') }}, 2) AS daily_trips_per_dc_fast_port,
    data_source
FROM {{ ref('stg_ev_stations') }}
