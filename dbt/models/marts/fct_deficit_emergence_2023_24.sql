-- Per district and rainfall series: when the 2023-24 deficit first showed (below P20, below P10),
-- how many of the seven months (Oct-Apr) it lasted, and the longest unbroken run.
select
    d.district_id,
    dd.district_name,
    dd.province,
    d.series,
    case d.series when 'crop' then 'Crops (cropland rainfall)'
                  else 'Pasture and water (whole-district rainfall)' end as series_label,
    d.first_p20_month,
    d.first_p20_visible,
    d.first_p10_month,
    d.first_p10_visible,
    d.months_below_p20,
    d.longest_run_p20,
    d.months_below_p10,
    coalesce(dec.declared_affected, false) as declared_affected
from {{ ref('stg_deficit_districts_2023_24') }} d
join {{ ref('stg_districts') }} dd using (district_id)
left join {{ ref('stg_declared_districts') }} dec using (district_id)
