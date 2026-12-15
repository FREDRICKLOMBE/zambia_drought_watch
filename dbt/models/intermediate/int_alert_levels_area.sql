-- Pasture and water: the same alert levels from whole-district (area-weighted) rainfall
-- (methodology Sections 1 and 7). For the 13 districts that use whole-district rainfall for
-- crops as well (cropland fallback), these equal the crop levels.
{{ alert_levels_from(ref('stg_indicators_monthly_area')) }}
