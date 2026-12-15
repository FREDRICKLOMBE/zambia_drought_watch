-- Alert level for every district and target month T, from the conditions at the end of
-- month T-1 (methodology Section 7). Covers every season, not only the 2023-24 replay.
-- Targets run from November to April: the first conditions of a season are October's.
-- Months with no observed total (the first months of the record) are left out.
with conditions as (
    select
        *,
        (month_start + interval '1 month')::date as target_month_start
    from {{ ref('stg_indicators_monthly') }}
    where extract(month from month_start) in (10, 11, 12, 1, 2, 3)
      and obs_total_mm is not null
)
select
    c.district_id,
    c.season,
    c.target_month_start,
    (c.target_month_start + 2)::date as issue_date,          -- the 3rd of month T
    c.month_start as conditions_month_start,
    c.window_type,
    c.obs_total_mm,
    c.p20_mm,
    c.p10_mm,
    c.percentile_rank,
    c.spi3,
    c.below_p20,
    c.below_p10,
    c.deficit_duration_months,
    c.dry_spell_decfeb_days,
    c.onset_status,
    c.data_version,
    {{ warning_count('c.below_p10', 'c.deficit_duration_months', 'c.dry_spell_decfeb_days') }} as warning_conditions,
    {{ alert_level('c.below_p20', 'c.below_p10', 'c.deficit_duration_months', 'c.dry_spell_decfeb_days') }} as level,
    concat_ws('; ',
        case when c.below_p20 then 'observed deficit < P20' end,
        case when c.below_p10 then 'observed deficit < P10' end,
        case when coalesce(c.deficit_duration_months, 0) >= 2
             then c.deficit_duration_months || ' months below P20' end,
        case when coalesce(c.dry_spell_decfeb_days, 0) >= 20
             then 'dry spell ' || c.dry_spell_decfeb_days::int || ' days (Dec-Feb)' end
    ) as triggers,
    -- ENSO context: Niño 3.4 for month T-2, the latest known on the alert date
    e.nino34_anom_c,
    e.enso_phase
from conditions c
left join {{ ref('int_enso_monthly') }} e
    on e.month_start = (c.target_month_start - interval '2 months')::date
