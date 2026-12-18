-- The mart applies the current test flag, including to historical orders.
select id, is_test
from {{ ref('customer_history') }}
where dbt_valid_to is null
