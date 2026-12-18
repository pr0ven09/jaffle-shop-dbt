select id, user_id, status, created_at, updated_at, lsn
from {{ ref('int_orders') }}
where not is_deleted
