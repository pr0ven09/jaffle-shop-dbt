{% snapshot customer_history %}
{{ config(target_schema='restricted', unique_key='id', strategy='timestamp',
          updated_at='updated_at', invalidate_hard_deletes=true) }}
select id, first_name, last_name, email, phone, is_test, created_at, cast(updated_at as timestamp) as updated_at
from {{ source('raw','customers') }}
{% endsnapshot %}
