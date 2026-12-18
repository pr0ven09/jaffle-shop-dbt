{% macro masked_field(field) %}
    {% set rule = var('customer_masking').get(field) %}
    {% if rule == 'initial' %}
        case when {{ field }} is not null then left({{ field }}, 1) || '***' end
    {% elif rule == 'phone_prefix' %}
        case when phone is null then null
             when length(phone) <= 4 then '****'
             else left(phone, 4) || repeat('*', length(phone) - 4) end
    {% elif rule == 'redact' %}
        case when {{ field }} is not null then '[redacted]' end
    {% else %}
        {{ exceptions.raise_compiler_error('Missing or unknown masking rule for ' ~ field) }}
    {% endif %}
{% endmacro %}
