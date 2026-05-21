
with source as (

    select * from {{ source('raw', 'crime_incidents') }}

),

msa_filter as (

    select zip_code from {{ ref('nashville_valid_zips') }}

),

staged as (

    select
        s.incident_occurred,
        s.incident_type,
        s.zip_code,

    
        case
            when s.incident_type ilike any (
                '%asslt%',
                '%assault%',
                '%robbery%',
                '%kidnap%',
                '%homicide%',
                '%murder%',
                '%rape%',
                '%sexual assault%',
                '%weapon offense%',
                '%aggrav asslt%'
            ) then 'Violent'

            when s.incident_type ilike any (
                '%theft%',
                '%larceny%',
                '%larc%',
                '%burglary%',
                '%burgl%',
                '%vandal%',
                '%damage prop%',
                '%shoplifting%',
                '%fraud%'
            ) then 'Property'

            when s.incident_type ilike any (
                '%drug%',
                '%marijuana%',
                '%controlled substance%',
                '%cocaine%',
                '%narcotic%'
            ) then 'Drug'

            when s.incident_type ilike any (
                '%police inquiry%',
                '%lost property%',
                '%found property%',
                '%recovery, stolen%',
                '%transport%',
                '%death natural%',
                '%death unnatural%',
                '%accidental injury%',
                '%civil case%',
                '%suicide%',
                '%overdose%',
                '%test only%'
            ) then 'Administrative'

            else 'Other'

        end as crime_category

    from source s
    inner join msa_filter m
        on s.zip_code = m.zip_code

)

select
    incident_occurred,
    incident_type,
    zip_code,
    crime_category

from staged