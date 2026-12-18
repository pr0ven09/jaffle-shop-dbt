{{ config(severity='warn', store_failures=true) }}
select o.id from {{ ref('orders') }} o
anti join {{ ref('payments') }} p on o.id = p.order_id
