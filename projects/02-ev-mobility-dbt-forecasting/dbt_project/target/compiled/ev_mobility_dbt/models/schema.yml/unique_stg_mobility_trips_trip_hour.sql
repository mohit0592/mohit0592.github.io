
    
    

select
    trip_hour as unique_field,
    count(*) as n_records

from "ev_mobility"."main"."stg_mobility_trips"
where trip_hour is not null
group by trip_hour
having count(*) > 1


