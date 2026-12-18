{% for stream in ['cdc_orders','cdc_payments'] %}
select '{{ stream }}' as stream, event_id
from {{ source('raw', stream) }}
where op is null or op not in ('r', 'c', 'u', 'd')
   or id is null or event_id is null or lsn is null
{% if not loop.last %} union all {% endif %}
{% endfor %}
