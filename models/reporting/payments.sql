select id, order_id, payment_method, amount, status, created_at, updated_at, lsn
from {{ ref('int_payments') }}
where not is_deleted
