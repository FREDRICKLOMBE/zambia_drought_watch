-- Every declared district is a hit or a miss; every other district is a false alert or a
-- correct negative.
select district_id
from {{ ref('fct_validation_2023_24') }}
where (declared_affected and watch_outcome_by_declaration not in ('hit', 'miss'))
   or (not declared_affected and watch_outcome_by_declaration not in ('false alert', 'correct negative'))
