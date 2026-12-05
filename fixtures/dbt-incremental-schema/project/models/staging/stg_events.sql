with source as (

    select * from prod_raw.app.events

),

deduplicated as (

    select *
    from source
    qualify row_number() over (partition by event_id order by _ingested_at desc) = 1

)

select
    event_id,
    user_id,
    lower(event_type) as event_type,
    event_ts,
    cast(event_ts as date) as event_date
from deduplicated
