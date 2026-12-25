
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    

select
    trip_hour as unique_field,
    count(*) as n_records

from "ev_mobility"."main"."mart_mobility_demand_features"
where trip_hour is not null
group by trip_hour
having count(*) > 1



  
  
      
    ) dbt_internal_test