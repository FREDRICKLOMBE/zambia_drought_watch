select
    district_id,
    start_date,
    season as season_start_year,
    rain_mm,
    median_mm,
    pct_of_median,
    diff_from_median_mm,
    low_climatology
from {{ source('zdw', 'indicators_dekad') }}
