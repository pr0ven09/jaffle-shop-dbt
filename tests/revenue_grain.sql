select order_date, payment_method
from {{ ref('daily_revenue') }}
group by order_date, payment_method
having count(*) > 1 or order_date is null or payment_method is null
