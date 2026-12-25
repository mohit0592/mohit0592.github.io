SELECT *
FROM {{ ref('mart_mobility_demand_features') }}
WHERE trip_count < 0 OR ev_kwh_demand < 0
