{% macro current_rows(stream) %}
with events as (
    select * from {{ source('raw', stream) }}
),
{% if is_incremental() %}
affected as (
    select distinct id
    from events
    where batch_id = (select max(batch_id) from {{ source('raw', 'delivery') }})
),
{% endif %}
latest as (
    select *
    from events
    {% if is_incremental() %}
    where id in (select id from affected)
    {% endif %}
    -- Delivery determines which keys to revisit. Source order determines state.
    qualify row_number() over (
        partition by id
        order by lsn desc, kafka_offset desc, event_id desc, ingested_at, batch_id
    ) = 1
)
-- Keep the delete marker so it can replace an older live row.
select op = 'd' as is_deleted, * from latest
{% endmacro %}
