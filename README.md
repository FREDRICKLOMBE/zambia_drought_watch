# Zambia Drought Watch

## Problem statement

Zambia’s 2023–24 drought damaged maize crops, depleted pasture and livestock herds, and reduced water availability. Agricultural and water planners need to know which districts are unusually dry for the time of year, how long the deficits have persisted, and where to check crops, fodder stocks, and water sources first.

## Project idea and justification

Zambia Drought Watch will help agricultural and water planners identify rainfall deficits during the current growing season and evaluate whether earlier alerts could improve preparedness. It will combine CHIRPS v3 rainfall estimates with fixed boundaries for all 116 districts in the selected dataset. Python will process the data, PostgreSQL will store district-month records and calculate rainfall indicators, and Tableau will show trends and priorities for field follow-up.

Supervised machine learning will use historical district rainfall to estimate whether the following month will fall below the district’s historical 20th percentile for that calendar month. The model will be tested on later growing seasons against a persistence baseline, using only rainfall data available at each simulated alert date.

Web scraping will collect titles, publication dates, source URLs, and relevant text from selected public drought reports where automated access is permitted. The reports will be checked against their original sources and used to document crop, livestock, pasture, and water impacts at the geographic scale and time period each report covers.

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

1. Download CHIRPS v3 rainfall and district boundaries. Verify usable rainfall coverage for all 116 districts across the historical baseline and the 2023–24 case study.
2. Aggregate rainfall by district and month in Python. Load it into PostgreSQL, check for duplicates and missing months, and calculate rolling three-month totals, historical percentiles, and deficit duration.
3. Scrape titles, publication dates, source URLs, and relevant text from public drought reports where automated access is permitted.
4. Train a supervised classifier to estimate whether next month’s rainfall will fall below the district’s historical 20th percentile for that calendar month. Account for CHIRPS release delays, test on later seasons, and compare lead time, missed events, and false alerts with a persistence baseline.
5. Build a Tableau dashboard with a national map, province and district filters, rainfall trends, and proposed field checks by alert level. Replay the 2023–24 season to show when follow-up would have been triggered.
6. Document the data, methods, results, and limitations in GitHub. Prepare a demo that follows one district through the case-study season.

## Deliverables

| MVP | Additional feature |
| --- | --- |
| Nationwide district-month rainfall dataset and reproducible Python and PostgreSQL pipeline | Excel workbook for checking dashboard totals |
| Tableau dashboard with a district follow-up ranking and proposed field checks by alert level | Read-only API for district rainfall summaries |
| 2023–24 rainfall and documented impact timeline with an alert replay | Q&A assistant with citations to published drought reports |
| Historical evaluation of a one-month-ahead risk flag against a persistence baseline | A/B test design and power calculation for two alert layouts |

## Tools and scope

Python will handle data ingestion, web scraping, spatial aggregation, statistics, and supervised model evaluation. PostgreSQL will store district-month records and run analytical queries. The boundaries are supplied as GeoJSON, and Tableau will present the results. The API is optional.

Rainfall deficits are a measure of meteorological drought. Estimating district-level crop losses, livestock losses, water shortages, or food insecurity would require separate observations matched by district and season. Backtest performance will determine whether the risk flag adds value over the baseline.
