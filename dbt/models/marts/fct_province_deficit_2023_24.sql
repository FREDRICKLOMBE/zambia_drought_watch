-- Province by month, October 2023 to April 2024: share of districts below P20 and P10.
-- For a heat map of where the deficit emerged and how it spread.
select
    series,
    case series when 'crop' then 'Crops (cropland rainfall)'
                else 'Pasture and water (whole-district rainfall)' end as series_label,
    province,
    month_start,
    month_start + interval '1 month' + interval '2 days' as visible_date,
    districts,
    below_p20,
    below_p10,
    share_p20,
    share_p10
from {{ ref('stg_deficit_provinces_2023_24') }}
