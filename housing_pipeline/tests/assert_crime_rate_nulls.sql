
select count(*) as null_count
from {{ ref('int_crime_index') }}
where incidents_per_1k is null
having count(*) > 10