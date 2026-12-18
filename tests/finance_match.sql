{{ config(enabled=var('compare_finance', false), severity='warn', store_failures=true) }}
with expected as (
    select * from {{ source('raw','finance') }}
), actual as (
    select * from {{ ref('daily_revenue') }}
    where order_date between (select min(order_date) from expected)
                         and (select max(order_date) from expected)
)
select order_date, payment_method, a.order_count as actual_count,
       f.order_count as expected_count, a.amount as actual, f.amount as expected
from actual a full outer join expected f using(order_date, payment_method)
where a.order_count is distinct from f.order_count or a.amount is distinct from f.amount
