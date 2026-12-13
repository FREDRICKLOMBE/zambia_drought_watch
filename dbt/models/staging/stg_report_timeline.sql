-- Included, coded reports with the date that counts (zdw.timeline).
select
    report_id,
    list as report_list,
    event_date,
    date_basis,
    weeks_before_declaration,
    published_date,
    geographic_level,
    nullif(provinces_named, '') as provinces_named,
    nullif(districts_named, '') as districts_named,
    names_zambia,
    source_org,
    title,
    url,
    nullif(impact_crops, '') as impact_crops,
    nullif(impact_livestock, '') as impact_livestock,
    nullif(impact_pasture, '') as impact_pasture,
    nullif(impact_water, '') as impact_water,
    nullif(impact_food_security, '') as impact_food_security,
    key_facts,
    draft as is_draft
from {{ source('zdw', 'report_timeline') }}
