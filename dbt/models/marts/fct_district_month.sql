-- Observed conditions at the end of each rainy-season month, for maps and time series.
select
    i.district_id,
    d.district_name,
    d.province,
    i.month_start,
    i.season,
    i.window_type,
    i.monthly_mm,
    i.obs_total_mm,
    i.p20_mm,
    i.p10_mm,
    i.percentile_rank,
    i.spi3,
    i.below_p20,
    i.below_p10,
    i.deficit_duration_months,
    i.dry_spell_days,
    i.dry_spell_decfeb_days,
    i.onset_status,
    i.onset_date,
    i.onset_delay_days,
    r.data_version,
    i.base_period
from {{ ref('stg_indicators_monthly') }} i
join {{ ref('stg_districts') }} d using (district_id)
left join {{ ref('stg_rainfall_monthly') }} r using (district_id, month_start)
