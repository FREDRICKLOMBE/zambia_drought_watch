select
    k.district_id,
    d.district_name,
    d.province,
    k.start_date,
    k.season_start_year,
    k.rain_mm,
    k.median_mm,
    k.pct_of_median,
    k.diff_from_median_mm,
    k.low_climatology,
    k.data_version
from {{ ref('stg_indicators_dekad') }} k
join {{ ref('stg_districts') }} d using (district_id)
