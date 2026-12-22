# Tableau dashboard specification

## Purpose and view

Build a 2023–24 district follow-up dashboard from `data/tableau/` exports. Default the snapshot to issue date 3 February 2024, which surfaces the leading follow-up districts before the national declaration. Show CHIRPS v3 Final, 1991–2020 baseline, issue date and observed-through date in the header.

### Filters

- Issue date / target month (October 2023–April 2024; alert exports begin November)
- Province (all 10 provinces) and district
- Sector: crops, pasture, water
- Observed level: None, Watch, Warning, Alert

### Sheets

1. **District map:** fill by crop `level`, with a sector toggle to `level_pasture_water`; allow percentile rank and duration overlays. Use a distinct inset for the Upper Zambezi catchment. Never treat catchment rainfall as a district alert.
2. **Follow-up queue:** sort by exported `priority_rank`; display district, province, crop level, pasture/water level, change, triggers, percentile rank, deficit duration, dry-spell days and proposed checks. Do not recalculate the ranking in Tableau.
3. **Rainfall trend:** district monthly rainfall and observed rolling total against P20/P10; label October/November season-to-date windows. Include a province monthly share-below-P20 heatmap.
4. **Alert replay:** monthly exact-level counts with early-warning dates, checked impact publication/onset dates, national declaration and separate catchment track.
5. **District detail:** show crop, pasture and water checks independently, along with report IDs and linked evidence for the selected geography.

## CSV sources and fields

| Export | Use |
|---|---|
| `districts.csv` and `districts.geojson` | District identity, province, geometry, rainfall weighting/fallback metadata |
| `followup_ranking.csv` | Rank, levels, triggers, checks, changes, rainfall and observed dates |
| `alert_levels.csv` | Alert history, separate crop and pasture/water levels, model and ENSO context |
| `district_month.csv` | Monthly rain, rolling totals, percentiles, P20/P10 flags, duration and dry spells |
| `province_deficit_2023_24.csv` | Province-month share and count below P20/P10 |
| `timeline_2023_24.csv` | Event dates and observed alert counts |
| `impact_sectors_2023_24.csv` | Checked report, sector, geography, publication/onset and deficit lead |
| `deficit_emergence_2023_24.csv` | District first visibility and deficit duration by crop/area series |
| `validation_2023_24.csv` | Declared-district comparison at declaration date |
| `catchment_month.csv` | Upper Zambezi upstream water-supply context only |

Relate district-level exports by `district_id`; align alert/ranking on `issue_date` and rainfall on `month_start`. Do not join report-level data on district without respecting each report’s area and geographic level. Filter to season 2023–24. Exclude draft reports by default; display provisional rows only with a conspicuous provisional label and outside headline totals.

## Interpretation and checks

Meteorological alerts are observed rainfall conditions, not confirmed impacts. Report publication dates can lag impact onset, and many reports are national/provincial. Model risk and Niño 3.4 are context only; neither changes observed levels. Use crop-weighted alerts for crop checks, whole-district rainfall for pasture/water checks, and the documented area-weighted fallback for Western Province, Livingstone and Lunga. Present proposed checks as field follow-up prompts, not verified damage estimates.

Before release, reconcile district counts (116 per issue date), counts by level, province shares, ranking rows, impact report/sector counts and declared outcomes to the Excel workbook. Check that each fallback district’s crop series is area-weighted and that Upper Zambezi records do not enter district totals.
