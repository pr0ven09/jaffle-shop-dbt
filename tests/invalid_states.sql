select id from {{ ref('orders') }}
where status is null or status not in ('placed','shipped','completed','return_pending','returned')
union all
select id from {{ ref('payments') }}
where status is null or status not in ('pending','success','failed')
   or amount is null or payment_method is null or order_id is null
