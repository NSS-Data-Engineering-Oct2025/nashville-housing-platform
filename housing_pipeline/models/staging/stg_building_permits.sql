
with source as (

    select
        permit_number,
        permit_type,
        date_issued,
        zip_code,
        construction_cost

    from {{ source('raw', 'building_permits') }}

),

msa_filter as (

    select zip_code
    from {{ ref('nashville_valid_zips') }}

),

deduplicated as (

    select
        s.permit_number,
        s.permit_type,
        s.date_issued,
        s.zip_code,
        s.construction_cost

    from source s
    inner join msa_filter m on s.zip_code = m.zip_code

    qualify row_number() over (
        partition by s.permit_number
        order by s.date_issued desc
    ) = 1

)

select
    permit_number,
    permit_type,
    date_issued,
    zip_code,
    construction_cost

from deduplicated