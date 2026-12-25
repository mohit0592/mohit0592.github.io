
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select expansion_priority_score
from "ev_mobility"."main"."mart_ev_expansion_priority"
where expansion_priority_score is null



  
  
      
    ) dbt_internal_test