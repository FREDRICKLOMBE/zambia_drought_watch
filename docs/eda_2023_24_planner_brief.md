# Zambia Drought Watch: 2023–24 EDA and planner brief

**Evidence base.** This brief uses the committed Tableau exports in `data/tableau/`, the dbt mart definitions in `dbt/models/marts/`, and the checked report coding in `data/reference/impact_reports.csv`. Rainfall is CHIRPS v3 Final, compared with district calendar-month historical distributions for 1991–2020. A monthly alert is dated the 3rd of the month and uses observations through the last day of the previous month. Reports marked `coder = Claude (draft)` are excluded from impact claims and lead-time summaries. Report publication is a late proxy for impact timing, not a verified impact onset.

## Executive summary

The analysis joins the district-month rainfall indicators and observed alert levels to the checked 2023–24 report timeline, district follow-up ranking, declared-district validation, and historical backtest marts. It compares each district’s rolling three-month rainfall (season-to-date in October and November) with its 1991–2020 calendar-month distribution, then checks persistence, lower-tail severity, and dry spells. Crop signals use cropland-weighted rainfall except for the documented 13 fallback districts, where the warehouse uses area-weighted rainfall. Pasture and water signals use area-weighted district rainfall.

Rainfall deficits emerged first in Western and Southern provinces in November 2023, spread across the west, Copperbelt and Eastern Province by January, and reached every province by March. The south-west had the longest persistence: median six months below P20 in Western and five in Southern. These are meteorological signals, not proof of crop loss or water shortage. Independently checked reports later document crop, livestock, pasture and water impacts, with geographic precision varying from national to district level.

The one-month-ahead models do not justify replacing observed alerts. The ENSO-logistic model’s December–March Brier skill against climatology was 0.007 (95% interval −0.021 to 0.038), and its gain over the rainfall-only logistic model was also inconclusive. In the 2023–24 replay, observed Watch reached 59 of the 84 declared districts by the 29 February declaration, with four false alerts and median lead of 8.1 weeks among hits. Keep warehouse alerts as a transparent monitoring and follow-up tool, pair them with field verification, and show forecast risk only as context.

## EDA findings

- All 116 districts fell below P20 at least once in the 2023–24 season; 112 fell below P10 at least once.
- Western districts had a median of 6 of 7 months below P20 and Southern districts 5. Northern and Luapula had the shortest median duration, 2 months.
- By March 2024, at least 91% of districts in every province were below P20. The sequence began in Western/Southern (November), expanded to North-Western/Copperbelt/Eastern (January), reached Central/Lusaka/Luapula/Muchinga (February), and Northern (March).
- The February 3 follow-up ranking puts Zambezi first, followed by Shangombo, Sikongo and Nalolo (tied), then Mongu, Kalabo, Luampa, Lukulu, Senanga and Mitete. The first ten are in North-Western and Western provinces. These rankings are triage order, not measured damage or a claim that other districts are safe.
- On 29 February, the Watch validation had 59 hits, 25 misses, 4 false alerts and 28 correct negatives against the project’s weak 84-district declaration label (POD 0.70; FAR 0.06). This reflects the declaration list, not ground truth for rainfall or impact.

## 1. Tableau dashboard specification

### Data sources and relationships

Use only the case-study rows (`is_case_study = TRUE` or `season = '2023-24'`) from the exported marts. Relate on stable `district_id`; use `target_month_start`/`issue_date` for alerts and rankings, `month_start` for rainfall, and `report_id` for report/timeline detail. Use `districts.csv` for geometry and province/district labels.

| CSV | Dashboard role | Main fields |
| --- | --- | --- |
| `followup_ranking.csv` | Primary district queue; filter to 2023–24 | `priority_rank`, `issue_date`, `district_id`, district/province, `level`, `level_pasture_water`, `change_from_last_month`, `triggers`, `obs_total_mm`, `p20_mm`, `percentile_rank`, `deficit_duration_months`, `dry_spell_decfeb_days`, `crop_checks`, `pasture_checks`, `water_checks`, `observed_window_label`, `data_version` |
| `district_month.csv` | Rainfall trend and historical comparison | `month_start`, `monthly_mm`, `obs_total_mm`, `p20_mm`, `p10_mm`, `percentile_rank`, `spi3`, `below_p20`, `below_p10`, `deficit_duration_months`, `dry_spell_decfeb_days`, `window_type`, `data_version` |
| `alert_levels.csv` | Alert history, sector split, triggers and context | `issue_date`, `level`, `level_pasture_water`, trigger fields, rainfall values, `model_risk_context`, `enso_phase`, `observed_through_date` |
| `timeline_2023_24.csv` | Replay tracks and checked impact events | `event_date`, `track`, `label`, `report_id`, `url`, `districts` |
| `impact_sectors_2023_24.csv` | Impact sector evidence with footprint and rainfall lead | `sector_label`, `area`, `area_districts`, `published`, `reported_onset`, `deficit_first_visible`, `deficit_median_visible`, `weeks_deficit_before_report`, `report_id`, `url` |
| `validation_2023_24.csv` | Declaration cross-check | `declared_affected`, level reached by declaration, `watch_outcome_by_declaration`, `watch_weeks_before_declaration` |
| `deficit_emergence_2023_24.csv` | District onset and duration | `series`, `first_p20_visible`, `first_p10_visible`, `months_below_p20`, `longest_run_p20`, `months_below_p10`, `declared_affected` |
| `province_deficit_2023_24.csv` | Province-level monthly prevalence | `series`, `province`, `month_start`, district share/count below P20/P10 |
| `catchment_month.csv` | Separate upstream-water context panel | Upper Zambezi catchment monthly rainfall/deficit fields; never join as a district alert |

### Layout and interaction

1. **Header:** “Zambia Drought Watch | 2023–24 replay”; show data vintage (CHIRPS Final), baseline (1991–2020), selected issue date, and observed-through date.
2. **Filters:** issue date/month (default 3 February 2024 for the early follow-up snapshot), province, district, sector (crop / pasture / water), and alert level. District selection filters all views; province filter includes all 10 provinces.
3. **Map:** district fill by selected sector’s observed level (`level` for crops; `level_pasture_water` for pasture/water). Provide a toggle to show percentile rank or months below P20. Use separate symbols/hatching for any forecast context. Show upper Zambezi catchment as its own inset/line panel, not a district fill.
4. **Ranked follow-up table:** sort by warehouse `priority_rank`; display rank, district, province, crop level, pasture/water level, change, percentile, deficit duration, dry-spell days, observed-through date and suggested checks. Keep all three check fields visible in the district detail pane. Do not recompute rank in Tableau.
5. **Rainfall trend:** district monthly rainfall bars/line plus P20/P10 thresholds and rolling observed total; show October/November season-to-date window label. Add a province comparison view of share of districts below P20 through time.
6. **Alert replay and evidence:** timeline tracks monthly observed Watch/Warning/Alert counts, checked impact publication/onset events, declaration, and Upper Zambezi context. Clicking an impact opens report ID, source, footprint, date type, and link. Label report onset separately from publication date.
7. **Definitions/limitations:** alert is meteorological; reported impacts are separate observations. Model risk and Niño 3.4 are context only. State that report coverage is often national/provincial and publication can lag onset. Mark district follow-up checks as proposed operational checks.

### Proposed field checks from the mart

Display `crop_checks`, `pasture_checks`, and `water_checks` from `followup_ranking.csv` verbatim and independently according to the corresponding sector level. The seed-backed actions range from reviewing crop-condition reports and confirming with agriculture officers at Watch, to field crop/pasture checks and fodder-stock checks at Warning, and prioritised visits plus escalation and preparation for water repairs/feed at Alert. Include the trigger text so staff can see why a row was ranked. These are project proposals and the mart itself says they require review against the National Drought Plan.

## 2. 2023–24 rainfall and impact timeline

Alert counts below are districts at that exact level on the issue date, not cumulative counts. Rainfall alerts use data through the preceding month. The first report dates below refer only to checked rows. National and provincial impact records must not be interpreted as district-confirmed impacts.

| Date / period | Observed rainfall and alert replay | Documented impacts / interpretation |
| --- | --- | --- |
| 5 Oct 2023 | First early warning naming Zambia in the timeline (R109 GEOGLAM); forecast, not observed drought. | No impact inference from the warning. |
| 3 Nov 2023 | Five Western districts entered Warning (their October season-to-date rainfall was already below P10). | No checked impact report yet. |
| 3 Dec 2023 | Five Western districts at Alert; south-west deficit becomes visible. Western/Southern districts are the first persistent deficit area. | No checked impact report yet. |
| Jan 2024 | By 3 Jan, 7 Alert and 6 Watch districts. North-Western, Copperbelt and Eastern deficits emerge during January. | Checked reports later identify mid-January as onset; onset date is retrospective. |
| 3 Feb 2024 | 19 Alert, 19 Warning, 19 Watch. Rank the south-west and Zambezi corridor for first field checks. | R016 (USDA; published 6 Jun) states dry spells since mid-January across seven provinces and crop losses; it is a retrospective onset report, not contemporaneous confirmation. |
| 29 Feb / 3 Mar 2024 | National drought emergency declared 29 Feb. On 3 Mar: 60 Alert, 23 Warning, 19 Watch; Feb conditions are now visible in the completed-month replay. | First checked impact reports published 4 Mar (R038 UNICEF and R039 UN). R039 describes dry spell from 11 Jan, crop losses and lower water levels; national/provincial scale. |
| 2–4 Apr 2024 | By 3 Apr: 95 Alert, 15 Warning, 4 Watch. Every province is broadly affected; alert is still rainfall evidence. | R031 IFRC (2 Apr) documents dry spells since 20 Jan, pasture drying and boreholes/wells/rivers drying; names priority districts including Kalabo, Senanga, Shangombo, Sikongo, Sioma and Zambezi. R030 Save the Children (3 Apr) reports failed rains, livestock sales and drying local sources (national report with Western mention). |
| Apr–Jun 2024 reports | Rainfall persistence remains widespread, while late-season levels are not a substitute for impact checks. | R024 WFP (25 Apr) records livestock/fisheries affected by drying sources and crop/food-security impacts across seven provinces. R023 NASA (1 May) describes visibly smaller Kafue Flats/Lake Itezhi-Tezhi and maize withering. R003 OCHA (7 May) and R004 IFRC (27 May) give district-focused response footprints. R001 DMMU (published 4 May) records 84/116 districts affected, about 983,000 of 2.27m ha maize lost, pasture and water impacts nationally. R007 WFP (30 Jun) reports about 1m/2.2m ha crop failure and response to 23 worst-hit districts. |

The impact marts show the rainfall deficit was visible a median 12.8 weeks before crop reports, 17.6 weeks before livestock reports, 17.3 weeks before pasture reports, and 13.4 weeks before water reports. Those are leads over report publication, not verified leads over the onset of impacts. The Upper Zambezi catchment was below P20 from 3 Dec 2023 and below P10 from 3 Feb 2024; this is upstream water-supply context only.

## 3. Excel reconciliation workbook structure

Use one workbook with the following sheets. Preserve source field names in the raw tabs and record export file, extraction date and case-study filters in a `Read Me` sheet.

| Sheet | Grain / purpose | Required fields and checks |
| --- | --- | --- |
| `Read Me` | Workbook controls | Source CSV names, warehouse schema/model, extraction date, case season, date filter, rainfall vintage, baseline, dashboard filter defaults, definitions and known limitations. |
| `Districts` | 116 rows, one per district | `district_id`, district, province, fallback indicator if present in export; assert 116 unique IDs and 10 provinces. |
| `Dashboard_Ranking` | One district × issue date, 2023–24 | Imported `followup_ranking.csv`; preserve all fields. Check one row per district/date, rank ordering, filters, and sector check text. |
| `Dashboard_Rainfall` | One district × month | Imported `district_month.csv`; 2023-24 Oct–Apr only. Reconcile rainfall totals, P20/P10, percentile, below flags and deficit duration. |
| `Dashboard_Alerts` | One district × issue date | Imported `alert_levels.csv`; 2023–24 only. Check 116 districts per issue date, level nesting, exact level counts, and separate crop versus pasture/water levels. |
| `Dashboard_Impacts` | One report × sector | Imported `impact_sectors_2023_24.csv`; retain `report_id`, source, date, geographic level/area, sector and draft flag if present. Assert only verified reports in headline views; provisional rows, if ever included, must be separately marked and excluded from default totals. |
| `Check_Summary` | Metric × date × province/sector | Tableau value, SQL/dbt export value, difference, tolerance, pass/fail, filter description. Counts should match exactly; rainfall values to 0.001 mm; shares/percentages to 0.01 percentage point. |
| `Exceptions` | One failed reconciliation per row | Metric, date, geography, dashboard value, mart value, variance, suspected cause, owner/status. |

Recommended checks: (a) distinct districts by issue date = 116; (b) alert counts by `issue_date × level` match `alert_levels.csv`, and level totals sum to 116; (c) Watch ≤ Warning ≤ Alert cumulative counts; (d) ranking counts equal 116 per case-study date and ranks follow the exported order; (e) province deficit shares equal `province_deficit_2023_24.csv`; (f) report counts/sector counts match `impact_sectors_2023_24.csv` after excluding drafts; (g) declaration outcomes reconcile to 84 declared districts and the published hit/miss/false-alert/correct-negative totals; (h) rainfall totals, P20/P10, and duration reconcile by district/month; (i) fallback districts use the area-weighted series for the crop alert, and those values/levels equal the pasture-water series for the 13 fallback districts; (j) no Upper Zambezi row is counted as a district.

## 4. Historical one-month-ahead risk-flag evaluation

The target is whether rainfall in month T falls below the district’s training-season P20 for that calendar month. Evaluation is expanding-window by season, 2001–02 to 2025–26 (25 test seasons, 20,300 district-months, 4,417 events); Final rainfall stands in for unavailable archived Preliminary data, so the result is an optimistic upper bound. The model flag is available one target month ahead by design, but this does not establish a useful operational lead over impacts.

| Method | Skill / flags | Missed dry events | False alerts | Lead-time interpretation |
| --- | --- | ---: | ---: | --- |
| Rainfall-only classifier | F1 0.356; Brier skill vs climatology −0.025 (95% CI −0.044 to −0.007); ROC AUC 0.536; flags 95% of district-months | 198 | 15,034 | Nominally one month ahead, but the near-always-on flag is not selective or useful as a district visit list. |
| Persistence baseline | F1 0.206 | 3,554 | 3,090 | Reactive baseline; lower false-alert volume but misses many target-month events. |
| Climatology | Reference probability; model’s Brier skill is negative | Not supplied as a binary alert in the report | Not supplied as a binary alert in the report | No event-level lead-time comparison is defined for this probability baseline. |
| ENSO-logistic (December–March) | Brier skill vs climatology 0.007 (95% interval −0.021 to 0.038); gain over rainfall-only logistic 0.0015 (−0.024 to 0.029); neither test passes | At fixed 0.30 cutoff: 2,342 (vs 2,638 rainfall-only logistic) | 582 (vs 0 rainfall-only logistic) | One-month-ahead formulation; no historical evidence of reliable added lead/skill. |

For the 2023–24 season alone, rainfall-only model F1 was 0.530 versus persistence 0.413, but it flagged all 812 district-months (519 false alerts) and had Brier skill −0.007. ENSO-logistic looked better in this single strong El Niño season (BSS 0.130; 130 missed and 138 false alerts) but that does not persist over the 25-season test. Keep model outputs as clearly labelled context; use observed rainfall levels for monitoring and field triage. For a separate operational comparison, the observed Watch preceded the first checked report publication in 79/83 districts with a median 4.3 weeks, but report-date leads are not the same as forecast lead times or impact onset.

## Reproducibility pointers

- Rainfall/alert definitions and fallback list: `docs/methodology.md` Sections 1, 3, 7.
- Impact findings and province progression: `docs/results/stage5b_impacts.md`.
- Declaration validation: `docs/results/stage5_validation.md`.
- Historical model results: `docs/results/stage3_backtest.md` and `docs/results/stage3c_enso_logistic.md`.
- Report date/lead-time treatment: `docs/results/stage4_lead_times.md` and `docs/report_coding.md`.
- Tableau source guidance: `docs/dashboard.md`.
