
select
    zip_code,
    permit_year,
    count(*) as row_count

from {{ ref('int_permit_activity') }}

group by
    zip_code,
    permit_year

having count(*) > 1