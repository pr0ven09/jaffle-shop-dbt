{{ config(materialized='table') }}
select cast(o.created_at as date) as order_date,
       p.payment_method,
       count(distinct o.id) as order_count,
       cast(sum(p.amount) * 0.01 as decimal(18,2)) as amount
from {{ ref('orders') }} o
join {{ ref('payments') }} p on p.order_id = o.id
left join {{ ref('customers') }} c on c.id = o.user_id
where p.status = 'success' and o.status <> 'returned'
  and (c.id is null or c.is_test = false)
group by 1, 2
