-- One row per district and month. rain_agri_mm is the series every indicator uses:
-- cropland-weighted, or area-weighted where the district falls back (methodology Section 1).
select
    district_id,
    month_start,
    version as data_version,
    rain_agri_mm,
    rain_area_mm,
    rain_crop_mm,
    valid_share
from {{ source('zdw', 'rainfall_monthly') }}
