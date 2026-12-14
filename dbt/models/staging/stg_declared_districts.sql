-- Districts declared drought-affected in 2023-24 (DMMU response plan, April 2024; report R002).
-- A weak validation label: methodology Section 8.
select
    district_id,
    declared_affected,
    nullif(people_in_need_class, '') as people_in_need_class
from {{ source('zdw', 'declared_districts_2024') }}
