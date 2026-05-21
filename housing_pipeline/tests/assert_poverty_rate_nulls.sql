
select count(*) as null_count
from {{ ref('int_zip_demographics') }}
where poverty_rate is null
having count(*) > 5