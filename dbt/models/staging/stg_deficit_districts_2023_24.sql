-- When the 2023-24 deficit first showed in each district and how long it lasted (zdw.impacts).
-- series: crop = cropland-weighted rainfall (crops), area = whole-district rainfall (pasture, water).
select
    district_id,
    series,
    first_p20_month,
    first_p20_visible,
    first_p10_month,
    first_p10_visible,
    months_below_p20,
    longest_run_p20,
    months_below_p10
from {{ source('zdw', 'deficit_districts_2023_24') }}
