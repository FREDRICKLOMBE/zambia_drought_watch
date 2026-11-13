# Zambia Drought Watch

Zambia Drought Watch is a data analytics capstone designed to help agricultural planners identify districts that may need follow-up during unusually dry growing seasons. It covers all 116 districts in the selected Zambia boundary dataset and uses the 2023–24 growing season as a historical case study.

## Objectives

- Monitor rainfall deficits nationwide by comparing each district’s latest available three-month rainfall total with historical totals for the same ending month.
- Reconstruct the 2023–24 growing season month by month to identify where deficits emerged, intensified, and persisted. Use published reports to contextualize documented agricultural impacts.
- Evaluate whether recent rainfall can flag unusually dry conditions one month ahead. Define an unusually dry target month as rainfall below the district’s historical 20th percentile for that calendar month.
- Give planners a Tableau dashboard with a national map, province and district filters, rainfall trends, and a ranked list for field follow-up. Display the observation date and label observed rainfall and predicted risk clearly.

## Data sources

| Source | Use |
| --- | --- |
| [CHIRPS v3](https://chc.ucsb.edu/data/chirps3) | Monthly gridded rainfall estimates for the historical baseline, case study, and evaluation |
| [geoBoundaries Zambia ADM2](https://www.geoboundaries.org/api/current/gbOpen/ZMB/ADM2/) | Fixed 2020 district boundaries from GRID3 and Zambia’s Office of the Surveyor General |
| [FAO Zambia drought case study](https://www.fao.org/in-action/drought-portal/preparedness/vulnerability-and-impact-assessment/national-case-studies/zambia/) | Context on drought and documented agricultural impacts |

## Work plan

1. Download rainfall and boundary files. Confirm that all 116 districts have usable rainfall coverage for the historical baseline and the 2023–24 case study.
2. Aggregate rainfall by district and month in Python and load the results into PostgreSQL. Check district identifiers, duplicates, missing observations, and incomplete three-month windows.
3. Calculate rainfall totals, historical percentiles, and deficit duration using SQL. Reconstruct the 2023–24 season and link relevant published evidence.
4. Build the Tableau dashboard with a national map, rainfall trends, and province and district filters.
5. Backtest the risk flag on later growing seasons. Apply the CHIRPS release lag so each simulated alert uses only data available at its issue date. Compare with a persistence baseline and report missed deficits and false alerts.
6. Document the data, methods, results, and limitations. Prepare a demo following one district through the case-study season.

## Deliverables

| MVP | Additional feature |
| --- | --- |
| Reproducible district-month dataset and Python/PostgreSQL pipeline | Excel workbook to reconcile dashboard totals |
| Interactive Tableau dashboard and district follow-up ranking | Read-only API for district rainfall summaries |
| Month-by-month case study of the 2023–24 growing season | Q&A assistant with citations to published drought reports |
| Historical risk flag evaluation against a persistence baseline | A/B test plan and power calculation for two alert layouts |

## Tools and scope

Python will handle data ingestion, spatial aggregation, statistics, and model evaluation. PostgreSQL will store district-month records and run analytical queries. The boundaries are supplied as GeoJSON, and Tableau will present the results. The API is optional.

Rainfall deficits are a measure of meteorological drought. Estimating district-level crop losses or food insecurity would require separate observations matched by district and season. Backtest performance will determine whether the risk flag adds value over the baseline.
