-- The SQL alert levels must equal the Python replay (zdw.evaluate) for 2023-24, so the
-- dashboard and the written results never disagree. October has no earlier conditions
-- in the season, so the Python replay must show None there.
select p.district_id, p.target_month_start, p.level as python_level, s.level as sql_level
from {{ ref('stg_replay_alerts') }} p
left join {{ ref('fct_alert_levels') }} s using (district_id, target_month_start)
where (s.level is null and p.level <> 'None')
   or (s.level is not null and s.level <> p.level)
