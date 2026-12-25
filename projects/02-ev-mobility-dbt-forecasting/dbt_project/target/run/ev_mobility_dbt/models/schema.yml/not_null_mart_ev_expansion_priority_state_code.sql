
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select state_code
from "ev_mobility"."main"."mart_ev_expansion_priority"
where state_code is null



  
  
      
    ) dbt_internal_test