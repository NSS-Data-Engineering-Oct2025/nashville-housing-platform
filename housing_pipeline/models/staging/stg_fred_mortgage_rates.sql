
with source as (

    select
        observation_date,
        rate,
        series_id

    from {{ source('raw', 'fred_mortgage_rates') }}

),

deduplicated as (

    select
        observation_date,
        rate,
        series_id

    from source

    qualify row_number() over (
        partition by observation_date
        order by observation_date
    ) = 1

)

select
    observation_date,
    rate,
    series_id

from deduplicated