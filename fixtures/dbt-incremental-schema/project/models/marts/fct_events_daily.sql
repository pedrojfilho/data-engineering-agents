{{ config(
    materialized='incremental',
    incremental_strategy='merge'
) }}

select
    event_date,
    user_id,
    count(*) as events,
    count_if(event_type = 'purchase') as purchases,
    max(event_ts) as last_event_ts
from {{ ref('stg_events') }}
{% if is_incremental() %}
where event_date > (select max(event_date) from {{ this }})
{% endif %}
group by event_date, user_id
