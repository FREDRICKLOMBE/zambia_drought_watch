# Dashboard files for Tableau Public

`python -m zdw.warehouse export` writes these files to `data/tableau/`. Each CSV is one dbt mart (schema `zdw_marts`). Dates are `YYYY-MM-DD`, true/false columns are `TRUE`/`FALSE`, and empty cells are missing values.

| File | One row per | Use it for |
| --- | --- | --- |
| `districts.geojson` | district | The map layer (district boundaries) |
| `districts.csv` | district | Names, provinces, and whether rainfall is cropland- or area-weighted |
| `alert_levels.csv` | district and target month (Nov–Apr), every season | Watch / Warning / Alert map and history; `is_case_study` marks 2023–24 |
| `district_month.csv` | district and month (Oct–Apr), every season | Observed deficit, P20 and P10, percentile rank, SPI-3, dry spells, onset status |
| `dekad_rainfall.csv` | district and dekad | Rainfall against the 1991–2020 median within the season |
| `onset_seasons.csv` | district and season | Onset date, status and delay |
| `enso_month.csv` | month | Niño 3.4 anomaly and phase (seasonal context) |
| `report_timeline.csv` | included report | Impact and early-warning timeline; `is_draft = TRUE` rows are not checked yet |
| `district_lead_times.csv` | district | First 2023–24 Watch / Warning / Alert, the first report naming the district or its province, and the lead time in weeks |
| `followup_ranking.csv` | district and target month, every season | The ranked follow-up list: `priority_rank` within each alert date, the crop `level` and `level_pasture_water`, whether it escalated, the triggers, and the checks by sector (`crop_checks`, `pasture_checks`, `water_checks`) |
| `alert_level_checks.csv` | alert level | The rule and proposed field checks for each level (for a legend or tooltip) |
| `validation_2023_24.csv` | district | Declared drought-affected or not, and whether the Watch came before the declaration (`watch_outcome_by_declaration`: hit, miss, false alert, correct negative) |
| `catchment_month.csv` | rainy-season month | Upper Zambezi rainfall above Lake Kariba against its own 1991–2020 thresholds: context for water checks. Empty until `python -m zdw.catchment` has been run |
| `catchment_upper_zambezi.geojson` | catchment | The catchment outline, for a context map |
| `backtest_season_skill.csv` | test season | Why the model flag was dropped: hits, false alarms and Brier scores by season |
| `timeline_2023_24.csv` | event | The 2023–24 timeline: early warnings naming Zambia, the number of districts at each level on each alert date, Upper Zambezi catchment months below P20/P10, impact reports by sector, and the declaration. `track` and `track_order` give the rows |
| `province_deficit_2023_24.csv` | series, province and month | Share of each province's districts below P20 and P10, October 2023 to April 2024: where the deficit emerged and how it spread |
| `deficit_emergence_2023_24.csv` | district and series | When the deficit first showed in each district (below P20, below P10), months below P20 and the longest run; `series` = `crop` or `area` |
| `impact_sectors_2023_24.csv` | report and sector | Each checked impact report against the deficit in its own area: `weeks_deficit_before_report` (positive = rainfall showed first) |

## Connecting the files in Tableau Public

1. **Connect → To a File → Spatial file**, and open `districts.geojson`.
2. In the data source pane, **Add** a connection to a **Text file**, and open `alert_levels.csv`.
3. Drag `alert_levels.csv` next to the GeoJSON so Tableau draws a relationship, and relate them on `district_id`.
4. Add the other CSVs the same way, all related on `district_id`. `enso_month.csv`, `report_timeline.csv`, `backtest_season_skill.csv`, `timeline_2023_24.csv`, `province_deficit_2023_24.csv` and `impact_sectors_2023_24.csv` have no `district_id`: use them in their own sheets, or relate `enso_month.month_start` to the month you show.
5. Check the data types after connecting: the date columns should show as dates, and `level_rank`, the `_mm` columns and the lead-time columns as numbers.

## Suggested sheets

- **2023–24 timeline** (`timeline_2023_24.csv`): `event_date` (exact date) on Columns, `track` on Rows sorted by `track_order`, Circle marks, `label` on Tooltip and `districts` on Size. Add a reference line at 29 February 2024. It shows forecasts from October, rainfall levels from November, and impact reports from March onwards.
- **Deficit emergence** (`province_deficit_2023_24.csv`, filter `series = crop`): `month_start` (month) on Columns, `province` on Rows, Square marks coloured by `share_p20`. It shows the deficit starting in Western and Southern and spreading north-east.

- **Alert map:** district polygons coloured by `level` for the chosen `target_month_start` (filter `is_case_study` for 2023–24). Colour order: None, Watch, Warning, Alert (sort by `level_rank`). Tooltip: `triggers`, the observed total against P20, and the ENSO phase marked as context.
- **District history:** `obs_total_mm` against `p20_mm` and `p10_mm` over the months of a season, from `district_month.csv`.
- **Dekad rainfall:** `pct_of_median` by dekad for a district and season.
- **2023–24 timeline:** the first Watch, Warning and Alert dates, against the early warnings, the reported onset of the dry spell, the first impact reports and the 29 February 2024 declaration.
- **Lead times:** `watch_lead_weeks_published` and `watch_lead_weeks` by district, with a reference line at zero (positive = the alert came first).
- **Follow-up list:** a table from `followup_ranking.csv`, filtered to one `issue_date`, sorted by `priority_rank`, showing district, province, level, change from last month, triggers and field checks. Use the same month filter as the alert map.
- **Validation:** a map coloured by `watch_outcome_by_declaration` from `validation_2023_24.csv`, with the hits, misses and false alerts counted beside it.
- **Model results:** share of months flagged and Brier score against climatology by season, to show why the model is context only.

## Label fields

`alert_levels.csv` (and `followup_ranking.csv`) carry ready-made labels, so the dashboard meets the labelling rules without calculated fields:

| Field | Example | Use |
| --- | --- | --- |
| `observed_window_label` | Observed: 3-month total, Nov–Jan 2024 | Tooltip and table header for the observed deficit |
| `data_version`, `observed_through_date` | final, 2024-01-31 | Tooltip: which CHIRPS version, and the last day of data behind the alert. `preliminary` in the current season until the Final data arrives; the window label then reads "Observed (Preliminary): …" |
| `level_definition` | Two or more of the Warning conditions at the same time | Tooltip definition of the level |
| `model_risk_label` | Forecast (context only, no skill in the backtest): February 2024 rainfall below P20 | Shown with `model_risk_context`, in a separate field and a different style (for example italic grey) |
| `enso_label` | Context only: Niño 3.4 anomaly for Dec 2023 (1991–2020 base), not the official ONI | Shown with `enso_phase` |

## Labelling rules (methodology Section 7)

- Show observed values and the model risk in separate fields, never as one score. Label `model_risk_context` and the ENSO phase as **context that does not set the level**.
- Name the window in every label (for example "Observed: 3-month total, Nov–Jan").
- Give each level a tooltip with its rule:
  - **Watch:** below P20.
  - **Warning:** one of below P10, two or more months below P20, or a 20-day dry spell.
  - **Alert:** two or more Warning conditions.
- Note that the ENSO phase uses a single month against 1991–2020, not NOAA's official Oceanic Niño Index.
- Credit the data on the dashboard: CHIRPS v3 (Climate Hazards Center, UC Santa Barbara), ESA WorldCover 2021, geoBoundaries, NOAA CPC Niño 3.4, and ReliefWeb for the report citations.

## Before publishing

Tableau Public makes the data behind a dashboard downloadable by anyone. Check every report row first. Do not publish while `report_timeline.csv` has `is_draft = TRUE` rows: filter them out, or check them in `data/reference/impact_reports.csv` and rerun `zdw.timeline`, `zdw.db load` and `zdw.warehouse all`.
