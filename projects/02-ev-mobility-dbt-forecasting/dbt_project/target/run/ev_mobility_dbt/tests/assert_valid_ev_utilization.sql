
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  SELECT *
FROM "ev_mobility"."main"."mart_ev_expansion_priority"
WHERE expansion_priority_score <= 0 OR evs_per_dc_fast_port <= 0
  
  
      
    ) dbt_internal_test