-- Alert level for every district and target month T, from the conditions at the end of
-- month T-1 (methodology Section 7). Covers every season, not only the 2023-24 replay.
-- Targets run from November to April: the first conditions of a season are October's.
-- Months with no observed total (the first months of the record) are left out.
{{ alert_levels_from(ref('stg_indicators_monthly')) }}
