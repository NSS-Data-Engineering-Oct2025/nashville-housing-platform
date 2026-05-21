
with permits as (

    select
        zip_code,
        year(date_issued)        as permit_year,
        count(*)                 as permit_count,
        sum(construction_cost)   as total_construction_cost

    from {{ ref('stg_building_permits') }}

    where date_issued is not null

    group by
        zip_code,
        year(date_issued)

)

select
    zip_code,
    permit_year,
    permit_count,
    total_construction_cost

from permits