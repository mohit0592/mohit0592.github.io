
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select dc_fast_ports
from "ev_mobility"."main"."stg_ev_stations"
where dc_fast_ports is null



  
  
      
    ) dbt_internal_test