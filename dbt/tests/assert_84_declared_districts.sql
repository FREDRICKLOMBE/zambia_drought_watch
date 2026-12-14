-- The declared list must hold all 116 districts, 84 of them declared affected.
select count(*) as n, count(*) filter (where declared_affected) as declared
from {{ ref('stg_declared_districts') }}
having count(*) <> 116 or count(*) filter (where declared_affected) <> 84
