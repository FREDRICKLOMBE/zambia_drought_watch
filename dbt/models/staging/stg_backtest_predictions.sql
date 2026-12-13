-- One-month-ahead model and baselines, one row per test district-month (Stage 3).
select
    fold,
    district_id,
    season,
    target_month_start,
    issue_date,
    data_version,
    target_mm,
    p20_target_mm,
    label as below_p20_observed,
    prob_model,
    cutoff,
    flag_model,
    prob_climatology,
    flag_persistence
from {{ source('zdw', 'backtest_predictions') }}
