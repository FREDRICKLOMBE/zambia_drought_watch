-- Watch / Warning / Alert for every district and target month, every season (Section 7).
-- The model risk is context only (Stage 3 found no skill); it exists for test seasons.
select
    a.district_id,
    d.district_name,
    d.province,
    a.season,
    a.season = '{{ var("case_study_season") }}' as is_case_study,
    a.target_month_start,
    a.issue_date,
    a.level,
    {{ level_rank('a.level') }} as level_rank,
    a.warning_conditions,
    a.triggers,
    a.conditions_month_start,
    a.window_type,
    a.obs_total_mm,
    a.p20_mm,
    a.p10_mm,
    a.percentile_rank,
    a.spi3,
    a.deficit_duration_months,
    a.dry_spell_decfeb_days,
    a.onset_status,
    a.nino34_anom_c,
    a.enso_phase,
    b.prob_model as model_risk_context,
    b.below_p20_observed as target_month_below_p20
from {{ ref('int_alert_levels') }} a
join {{ ref('stg_districts') }} d using (district_id)
left join {{ ref('stg_backtest_predictions') }} b using (district_id, target_month_start)
