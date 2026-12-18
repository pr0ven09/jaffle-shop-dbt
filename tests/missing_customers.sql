{{ config(severity='warn', store_failures=true) }}
select o.id from {{ ref('orders') }} o
anti join {{ ref('customers') }} c on o.user_id = c.id
