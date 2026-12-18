set timezone = 'UTC';

select order_date, payment_method, expected_count - actual_count as count_gap,
       expected - actual as usd_gap
from analytics_dbt_test__audit.finance_match
order by 1, 2;

select * from analytics_dbt_test__audit.payment_gap;

select date_trunc('hour', o.created_at) as hour_utc, o.status, count(*) as orders
from analytics.orders o
anti join raw.cdc_payments p on p.order_id = o.id
group by 1, 2 order by 1, 2;
