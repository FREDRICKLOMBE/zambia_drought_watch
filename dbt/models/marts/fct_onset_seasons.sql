select
    o.district_id,
    d.district_name,
    d.province,
    o.season,
    o.onset_status,
    o.onset_date,
    o.confirmed_date,
    o.onset_delay_days
from {{ ref('stg_onset_seasons') }} o
join {{ ref('stg_districts') }} d using (district_id)
