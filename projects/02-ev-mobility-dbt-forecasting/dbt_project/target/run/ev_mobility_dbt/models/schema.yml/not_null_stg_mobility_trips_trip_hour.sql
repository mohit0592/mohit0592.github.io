
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select trip_hour
from "ev_mobility"."main"."stg_mobility_trips"
where trip_hour is null



  
  
      
    ) dbt_internal_test