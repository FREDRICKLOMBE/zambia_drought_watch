-- The 2023-24 replay as computed in Python (zdw.evaluate). Used to check the SQL levels.
select
    district_id,
    target_month_start,
    issue_date,
    level,
    triggers,
    obs_total_mm,
    p20_mm,
    p10_mm,
    deficit_duration_months,
    dry_spell_decfeb_days,
    nino34_anom_c,
    enso_phase,
    prob_model,
    flag_model
from {{ source('zdw', 'replay_2023_24') }}
