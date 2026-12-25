
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  SELECT *
FROM "ev_mobility"."main"."mart_mobility_demand_features"
WHERE trip_count < 0 OR ev_kwh_demand < 0
  
  
      
    ) dbt_internal_test