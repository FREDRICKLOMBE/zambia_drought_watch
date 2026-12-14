-- 2023-24 alerts against the 84 declared districts (methodology Section 8), per district.
-- reached_<level>_by_declaration: an alert of that level was issued on or before 29 Feb 2024.
select
    l.district_id,
    l.district_name,
    l.province,
    d.declared_affected,
    d.people_in_need_class,
    l.first_watch,
    l.first_warning,
    l.first_alert,
    coalesce(l.first_watch <= '{{ var("declaration_date") }}'::date, false) as reached_watch_by_declaration,
    coalesce(l.first_warning <= '{{ var("declaration_date") }}'::date, false) as reached_warning_by_declaration,
    coalesce(l.first_alert <= '{{ var("declaration_date") }}'::date, false) as reached_alert_by_declaration,
    case
        when d.declared_affected and l.first_watch <= '{{ var("declaration_date") }}'::date then 'hit'
        when d.declared_affected then 'miss'
        when l.first_watch <= '{{ var("declaration_date") }}'::date then 'false alert'
        else 'correct negative'
    end as watch_outcome_by_declaration,
    l.watch_weeks_before_declaration
from {{ ref('fct_district_lead_times') }} l
join {{ ref('stg_declared_districts') }} d using (district_id)
