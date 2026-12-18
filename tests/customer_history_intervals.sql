with versions as (
    select id, dbt_valid_from, dbt_valid_to,
           lead(dbt_valid_from) over (partition by id order by dbt_valid_from) as next_start
    from {{ ref('customer_history') }}
)
select id, dbt_valid_from, dbt_valid_to
from versions
where dbt_valid_from is null or dbt_valid_to <= dbt_valid_from
   or (next_start is not null and (dbt_valid_to is null or dbt_valid_to > next_start))
