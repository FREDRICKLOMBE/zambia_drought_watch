-- Districts that use whole-district rainfall for crops as well (cropland fallback,
-- methodology Section 1) must get the same crop and pasture-and-water level.
select a.district_id, a.target_month_start, a.level, a.level_pasture_water
from {{ ref('fct_alert_levels') }} a
join {{ ref('stg_districts') }} d using (district_id)
where d.cropland_fallback
  and a.level is distinct from a.level_pasture_water
