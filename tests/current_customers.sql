-- Compare the latest export with the open snapshot rows. Return only customer IDs.
with active as (
    select * from {{ ref('customer_history') }} where dbt_valid_to is null
)
select id
from {{ source('raw','customers') }} r full join active h using (id)
where r.id is null or h.id is null
   or (r.first_name, r.last_name, r.email, r.phone, r.is_test, r.created_at, r.updated_at)
      is distinct from
      (h.first_name, h.last_name, h.email, h.phone, h.is_test, h.created_at, h.updated_at)
