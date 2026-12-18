select column_name
from information_schema.columns
where table_schema = '{{ ref("customers").schema }}'
  and table_name = '{{ ref("customers").identifier }}'
  and column_name not in ('id', 'is_test')
