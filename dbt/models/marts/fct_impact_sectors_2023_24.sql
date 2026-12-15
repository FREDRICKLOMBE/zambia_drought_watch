-- Each checked impact report, per sector, against the rainfall deficit in the report's own area.
-- weeks_deficit_before_report > 0: the deficit was visible before the report was published.
select
    s.*,
    case s.sector when 'crops' then 'Crops (maize)'
                  when 'food_security' then 'Food security'
                  when 'livestock' then 'Livestock'
                  when 'pasture' then 'Pasture'
                  when 'water' then 'Water' end as sector_label,
    r.title,
    r.url
from {{ ref('stg_impact_sectors_2023_24') }} s
left join {{ ref('stg_report_timeline') }} r using (report_id)
