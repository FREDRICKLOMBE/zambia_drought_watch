-- The first alert dates computed in SQL must equal those zdw.timeline used.
select l.district_id
from {{ ref('fct_district_lead_times') }} l
join {{ ref('stg_report_lead_times') }} r using (district_id)
where l.first_watch is distinct from r.first_watch
   or l.first_warning is distinct from r.first_warning
   or l.first_alert is distinct from r.first_alert
