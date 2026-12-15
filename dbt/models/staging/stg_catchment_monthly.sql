-- Upper Zambezi catchment above Lake Kariba: rainfall and observed-deficit indicators,
-- rainy-season months, 1991-2020 base (methodology Section 1). Context only.
select
    catchment_id,
    month_start,
    season,
    window_type,
    monthly_mm,
    obs_total_mm,
    p20_mm,
    p10_mm,
    n_base,
    percentile_rank,
    spi3,
    coalesce(below_p20, false) as below_p20,
    coalesce(below_p10, false) as below_p10,
    deficit_duration_months,
    valid_share,
    data_version,
    base_period
from {{ source('zdw', 'catchment_monthly') }}
