-- Ranked follow-up list (README objective 4): for every alert date, districts in order of
-- priority for field checks, with the checks proposed for their level (methodology Section 7).
-- Order: the higher of the crop level and the pasture-and-water level, then the crop level,
-- then the number of Warning conditions, then the driest observed deficit (lowest percentile
-- rank), then the longest deficit and dry spell. Each sector's checks follow its own level.
with levels as (
    select
        a.*,
        lag(a.priority_level_rank) over (partition by a.district_id, a.season order by a.target_month_start)
            as previous_level_rank
    from {{ ref('fct_alert_levels') }} a
)
select
    l.issue_date,
    l.target_month_start,
    l.season,
    l.is_case_study,
    rank() over (
        partition by l.target_month_start
        order by l.priority_level_rank desc, l.level_rank desc,
                 greatest(l.warning_conditions, coalesce(l.warning_conditions_pasture_water, 0)) desc, l.percentile_rank asc nulls last,
                 l.deficit_duration_months desc nulls last, l.dry_spell_decfeb_days desc nulls last
    ) as priority_rank,
    l.district_id,
    l.district_name,
    l.province,
    l.level,
    l.level_rank,
    case
        when l.previous_level_rank is null then 'first alert date of the season'
        when l.priority_level_rank > l.previous_level_rank then 'escalated'
        when l.priority_level_rank < l.previous_level_rank then 'eased'
        else 'unchanged'
    end as change_from_last_month,
    l.triggers,
    l.obs_total_mm,
    l.p20_mm,
    l.percentile_rank,
    l.deficit_duration_months,
    l.dry_spell_decfeb_days,
    c.ndp_stage,
    c.field_checks,
    l.crop_checks,
    l.level_pasture_water,
    l.triggers_pasture_water,
    l.percentile_rank_area,
    l.pasture_checks,
    l.water_checks,
    l.priority_level_rank,
    c.sources as field_checks_sources,
    l.observed_window_label,
    l.data_version,
    l.observed_through_date
from levels l
join {{ ref('alert_level_checks') }} c on c.level = l.level
