select
    district_id,
    season,
    status as onset_status,
    onset_date,
    confirmed_date,
    onset_doy,
    median_onset_doy,
    onset_delay_days
from {{ source('zdw', 'onset_seasons') }}
