
select
    county_fips,
    vintage_year,
    count(*) as row_count

from {{ ref('stg_census_county') }}

group by
    county_fips,
    vintage_year

having count(*) > 1