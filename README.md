# Zambia Drought Watch

Zambia Drought Watch helps agricultural and water planners identify districts that may need field follow-up during the current growing season, understand documented impacts of the 2023–24 drought, and evaluate whether earlier warnings could improve preparedness. The capstone covers all 116 districts in the selected Zambia boundary dataset.

## Objectives

- **Identify districts under rainfall stress.** Use the latest available CHIRPS estimates to compare each district’s rolling three-month rainfall total with historical totals for the same ending month. Map the severity and duration of deficits so field teams can prioritize checks on crops, pasture, and water sources.
- **Connect the 2023–24 drought to documented impacts.** Reconstruct when and where rainfall deficits emerged and persisted. Compare the timeline with published reports of maize losses, livestock deaths, pasture deterioration, and falling water levels. Record each report’s geographic coverage and reporting period.
- **Test whether earlier warnings are possible.** Evaluate a one-month-ahead flag for rainfall below the district’s historical 20th percentile for the target calendar month. Backtest on later growing seasons using data available at each simulated alert date. Compare with a persistence baseline and report lead time, missed events, and false alerts.
- **Turn alerts into preparedness actions.** Build a Tableau dashboard with a national map, province and district filters, rainfall trends, and a ranked list for follow-up. Show the observation date, label observed deficits and predicted risk, and pair alert levels with proposed checks on crop conditions, fodder stocks, and water-point levels. Replay the 2023–24 season to show when those checks would have been triggered.

## Data sources

| Source | Use |
| --- | --- |
| [CHIRPS v3](https://chc.ucsb.edu/data/chirps3) | Monthly gridded rainfall estimates for the historical baseline, case study, and evaluation |
| [geoBoundaries Zambia ADM2](https://www.geoboundaries.org/api/current/gbOpen/ZMB/ADM2/) | Fixed 2020 district boundaries from GRID3 and Zambia’s Office of the Surveyor General |
| [FAO Zambia drought case study](https://www.fao.org/in-action/drought-portal/preparedness/vulnerability-and-impact-assessment/national-case-studies/zambia/) | Context on drought and documented agricultural impacts |

## Work plan

1. Download rainfall and boundary files. Confirm that all 116 districts have usable rainfall coverage for the historical baseline and the 2023–24 case study.
2. Aggregate rainfall by district and month in Python and load the results into PostgreSQL. Check district identifiers, duplicates, missing observations, and incomplete three-month windows.
3. Calculate rainfall totals, historical percentiles, and deficit duration using SQL. Reconstruct the 2023–24 season and build a timeline of reported crop, livestock, pasture, and water impacts.
4. Build the Tableau dashboard with a national map, rainfall trends, province and district filters, and proposed field checks by alert level.
5. Backtest the risk flag on later growing seasons. Apply the CHIRPS release lag so each simulated alert uses only data available at its issue date. Compare with a persistence baseline and report lead time, missed deficits, and false alerts.
6. Document the data, methods, results, and limitations. Prepare a demo following one district through the case-study season.

## Deliverables

| MVP | Additional feature |
| --- | --- |
| Reproducible district-month dataset and Python/PostgreSQL pipeline | Excel workbook to reconcile dashboard totals |
| Interactive Tableau dashboard with district rankings and proposed field checks | Read-only API for district rainfall summaries |
| 2023–24 rainfall and documented impact timeline with an alert replay | Q&A assistant with citations to published drought reports |
| Historical risk flag evaluation against a persistence baseline | A/B test plan and power calculation for two alert layouts |

## Tools and scope

Python will handle data ingestion, spatial aggregation, statistics, and model evaluation. PostgreSQL will store district-month records and run analytical queries. The boundaries are supplied as GeoJSON, and Tableau will present the results. The API is optional.

Rainfall deficits are a measure of meteorological drought. Estimating district-level crop losses, livestock losses, water shortages, or food insecurity would require separate observations matched by district and season. Backtest performance will determine whether the risk flag adds value over the baseline.
