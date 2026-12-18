select
    id,
    {{ masked_field('first_name') }} as masked_first_name,
    {{ masked_field('last_name') }} as masked_last_name,
    {{ masked_field('email') }} as masked_email,
    {{ masked_field('phone') }} as masked_phone
from {{ ref('customer_history') }}
where dbt_valid_to is null
