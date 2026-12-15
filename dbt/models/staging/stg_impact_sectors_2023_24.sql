-- Each checked impact report, per sector it reports, against the deficit in its own area (zdw.impacts).
select
    report_id,
    sector,
    source_org,
    geographic_level,
    area,
    area_districts,
    published,
    reported_onset,
    series,
    deficit_first_visible,
    deficit_median_visible,
    share_below_p20_by_report,
    median_months_below_p20,
    weeks_deficit_before_report,
    catchment_first_p20_visible,
    weeks_catchment_before_report
from {{ source('zdw', 'impact_sectors_2023_24') }}
