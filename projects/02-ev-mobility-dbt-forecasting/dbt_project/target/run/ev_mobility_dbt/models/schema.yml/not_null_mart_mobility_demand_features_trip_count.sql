
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select trip_count
from "ev_mobility"."main"."mart_mobility_demand_features"
where trip_count is null



  
  
      
    ) dbt_internal_test