-- A district reaches Watch no later than Warning, and Warning no later than Alert.
select district_id, first_watch, first_warning, first_alert
from {{ ref('fct_district_lead_times') }}
where first_warning < first_watch or first_alert < first_warning
   or (first_warning is not null and first_watch is null)
   or (first_alert is not null and first_warning is null)
