
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select trip_count
from "ev_mobility"."main"."stg_mobility_trips"
where trip_count is null



  
  
      
    ) dbt_internal_test