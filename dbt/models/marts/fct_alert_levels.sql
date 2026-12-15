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
    b.below_p20_observed as target_month_below_p20,
    -- Labels required by methodology Section 7: name the window, show the data version and
    -- observation date, define each measure, and mark forecasts and ENSO as context.
    case a.window_type
        when '3-month' then 'Observed' || case when a.data_version = 'preliminary' then ' (Preliminary)' else '' end
            || ': 3-month total, '
            || to_char((a.conditions_month_start - interval '2 months')::date, 'Mon') || '–'
            || to_char(a.conditions_month_start, 'Mon YYYY')
        else 'Observed' || case when a.data_version = 'preliminary' then ' (Preliminary)' else '' end
            || ': season-to-date total, '
            || case when extract(month from a.conditions_month_start) = 10 then ''
                    else 'Oct–' end
            || to_char(a.conditions_month_start, 'Mon YYYY')
    end as observed_window_label,
    a.data_version,
    (a.conditions_month_start + interval '1 month - 1 day')::date as observed_through_date,
    c.rule as level_definition,
    -- Crops use the cropland series (the level above); pasture and water use whole-district
    -- rainfall (methodology Sections 1 and 7). Each sector's checks follow its own level.
    c.crop_checks,
    pw.level as level_pasture_water,
    {{ level_rank('pw.level') }} as level_rank_pasture_water,
    pw.warning_conditions as warning_conditions_pasture_water,
    pw.triggers as triggers_pasture_water,
    pw.obs_total_mm as obs_total_area_mm,
    pw.p20_mm as p20_area_mm,
    pw.percentile_rank as percentile_rank_area,
    pw.deficit_duration_months as deficit_duration_area_months,
    pw.dry_spell_decfeb_days as dry_spell_decfeb_area_days,
    cp.pasture_checks,
    cp.water_checks,
    greatest({{ level_rank('a.level') }}, {{ level_rank('pw.level') }}) as priority_level_rank,
    case when b.prob_model is null then null
         else 'Forecast (context only, no skill in the backtest): '
              || to_char(a.target_month_start, 'FMMonth YYYY') || ' rainfall below P20'
    end as model_risk_label,
    case when a.enso_phase is null then null
         else 'Context only: Niño 3.4 anomaly for ' || to_char((a.target_month_start - interval '2 months')::date, 'Mon YYYY')
              || ' (1991–2020 base), not the official ONI'
    end as enso_label
from {{ ref('int_alert_levels') }} a
join {{ ref('stg_districts') }} d using (district_id)
left join {{ ref('stg_backtest_predictions') }} b using (district_id, target_month_start)
join {{ ref('alert_level_checks') }} c on c.level = a.level
left join {{ ref('int_alert_levels_area') }} pw
    on pw.district_id = a.district_id and pw.target_month_start = a.target_month_start
left join {{ ref('alert_level_checks') }} cp on cp.level = pw.level
