-- Share of each province's districts below P20 and P10, month by month, October 2023 to April 2024.
select
    series,
    province,
    month_start,
    districts,
    below_p20,
    below_p10,
    share_p20,
    share_p10
from {{ source('zdw', 'deficit_provinces_2023_24') }}
