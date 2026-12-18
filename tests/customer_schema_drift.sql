-- Reject unclassified customer columns before the snapshot runs. Return names only.
{% set customers = source('raw', 'customers') %}
{% set expected = var('customer_control_fields') + (var('customer_masking').keys() | list) %}
with approved as (
    select unnest(['{{ expected | join("','") }}']) as column_name
), observed as (
    select column_name from information_schema.columns
    where table_catalog = '{{ customers.database }}'
      and table_schema = '{{ customers.schema }}'
      and table_name = '{{ customers.identifier }}'
)
select column_name,
       case when a.column_name is null then 'unclassified' else 'missing' end as issue
from observed o full join approved a using (column_name)
where a.column_name is null or o.column_name is null
