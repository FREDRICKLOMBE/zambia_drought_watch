-- First Watch / Warning / Alert in 2023-24 (from the SQL levels) against the first report
-- naming the district or its province (from zdw.timeline). Lead weeks > 0: alert first.
with firsts as (
    select
        district_id,
        min(issue_date) filter (where level_rank >= 1) as first_watch,
        min(issue_date) filter (where level_rank >= 2) as first_warning,
        min(issue_date) filter (where level_rank >= 3) as first_alert
    from {{ ref('fct_alert_levels') }}
    where is_case_study
    group by district_id
)
select
    d.district_id,
    d.district_name,
    d.province,
    f.first_watch,
    f.first_warning,
    f.first_alert,
    round(('{{ var("declaration_date") }}'::date - f.first_watch) / 7.0, 1) as watch_weeks_before_declaration,
    round(('{{ var("declaration_date") }}'::date - f.first_warning) / 7.0, 1) as warning_weeks_before_declaration,
    round(('{{ var("declaration_date") }}'::date - f.first_alert) / 7.0, 1) as alert_weeks_before_declaration,
    r.first_report_date,
    r.first_report_id,
    r.first_published_date,
    r.named_as,
    coalesce(r.reports_naming, 0) as reports_naming,
    round((r.first_report_date - f.first_watch) / 7.0, 1) as watch_lead_weeks,
    round((r.first_published_date - f.first_watch) / 7.0, 1) as watch_lead_weeks_published,
    round((r.first_report_date - f.first_warning) / 7.0, 1) as warning_lead_weeks,
    round((r.first_published_date - f.first_warning) / 7.0, 1) as warning_lead_weeks_published,
    round((r.first_report_date - f.first_alert) / 7.0, 1) as alert_lead_weeks,
    round((r.first_published_date - f.first_alert) / 7.0, 1) as alert_lead_weeks_published
from {{ ref('stg_districts') }} d
left join firsts f using (district_id)
left join {{ ref('stg_report_lead_times') }} r using (district_id)
