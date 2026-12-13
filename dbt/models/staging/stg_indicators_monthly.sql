-- Conditions at the end of each rainy-season month (October to April), 1991-2020 base.
select
    district_id,
    month_start,
    season,
    window_type,
    monthly_mm,
    obs_total_mm,
    p20_mm,
    p10_mm,
    percentile_rank,
    coalesce(below_p20, false) as below_p20,
    coalesce(below_p10, false) as below_p10,
    zero_threshold,
    spi3,
    deficit_duration_months,
    dry_spell_days,
    dry_spell_decfeb_days,
    current_dry_run_days,
    onset_status,
    onset_date,
    onset_delay_days,
    base_period
from {{ source('zdw', 'indicators_monthly') }}
