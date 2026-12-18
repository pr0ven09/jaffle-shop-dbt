{{ config(severity='warn', store_failures=true) }}
-- Require concurrent order activity.
with times as (
    select distinct source_ts
    from {{ source('raw','cdc_payments') }}
    where op <> 'r'
), intervals as (
    select lag(source_ts) over (order by source_ts) as gap_start, source_ts as gap_end
    from times
)
select gap_start, gap_end, count(*) as order_events
from intervals
join {{ source('raw','cdc_orders') }} o
  on o.source_ts > gap_start and o.source_ts < gap_end
where gap_end - gap_start > interval '1 hour'
group by gap_start, gap_end
