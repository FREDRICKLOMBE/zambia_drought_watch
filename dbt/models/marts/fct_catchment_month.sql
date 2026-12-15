-- Water-supply context for the dashboard (methodology Section 1): rainfall over the upper
-- Zambezi above Lake Kariba, against its own 1991-2020 thresholds. It never sets a
-- district's alert level. Empty until `python -m zdw.catchment` has been run.
select
    c.catchment_id,
    'Upper Zambezi above Lake Kariba' as catchment_name,
    c.month_start,
    c.season,
    c.season = '{{ var("case_study_season") }}' as is_case_study,
    c.window_type,
    c.monthly_mm,
    c.obs_total_mm,
    c.p20_mm,
    c.p10_mm,
    c.percentile_rank,
    c.spi3,
    c.below_p20,
    c.below_p10,
    c.deficit_duration_months,
    case when c.below_p10 then 'below P10'
         when c.below_p20 then 'below P20'
         else 'not below P20' end as deficit_class,
    case c.window_type
        when '3-month' then 'Observed: 3-month total, '
            || to_char((c.month_start - interval '2 months')::date, 'Mon') || '–'
            || to_char(c.month_start, 'Mon YYYY')
        else 'Observed: season-to-date total, '
            || case when extract(month from c.month_start) = 10 then '' else 'Oct–' end
            || to_char(c.month_start, 'Mon YYYY')
    end as observed_window_label,
    'Context only: upstream rainfall that feeds Lake Kariba; it does not set any district''s level'
        as context_label,
    c.valid_share,
    c.data_version,
    c.base_period
from {{ ref('stg_catchment_monthly') }} c
