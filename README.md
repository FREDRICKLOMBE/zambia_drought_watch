# Zambia Drought Watch

## Problem statement

Zambia’s 2023–24 drought damaged maize crops, depleted pasture and livestock herds, and reduced water availability. Agricultural and water planners need to know which districts are unusually dry for the time of year, how long the deficits have persisted, and where to check crops, fodder stocks, and water sources first.

## Project idea and justification

Zambia Drought Watch will help agricultural and water planners identify rainfall deficits during the current growing season and evaluate whether earlier alerts could improve preparedness for future seasons. It will combine CHIRPS v3 rainfall estimates with fixed boundaries for all 116 districts in the selected dataset. Python will process the data, PostgreSQL will store district-month records and calculate rainfall indicators, and Tableau will show trends and priorities for field follow-up.

Supervised machine learning will use historical district rainfall to estimate whether the following month will fall below the district’s historical 20th percentile for that calendar month. The model will be tested season by season, each season predicted from earlier seasons only, against persistence and climatology baselines, using only rainfall data available at each simulated alert date.

Web scraping will collect titles, publication dates, source URLs, and relevant text from selected public drought reports where automated access is permitted. The reports will be checked against their original sources and used to document crop, livestock, pasture, and water impacts at the geographic scale and time period each report covers.

The detailed rules for thresholds, data versions, evaluation, alert levels, and report coding are recorded in [docs/methodology.md](docs/methodology.md).

## Objectives

- **Identify districts under rainfall stress.** Use the latest available CHIRPS estimates to compare each district’s rolling three-month rainfall total with its own historical totals for the same ending month. Map the severity and duration of deficits so field teams can prioritize checks on crops, pasture, and water sources.
- **Connect the 2023–24 drought to documented impacts.** Reconstruct when and where rainfall deficits emerged and persisted. Compare the timeline with published reports of maize losses, livestock deaths, pasture deterioration, and falling water levels. Record each report’s geographic coverage and reporting period.
- **Test whether earlier warnings are possible.** Evaluate a one-month-ahead flag for rainfall below the district’s historical 20th percentile for the target calendar month. Backtest season by season, training only on earlier seasons and using data available at each simulated alert date. Compare with persistence and climatology baselines and report lead time, missed events, and false alerts.
- **Turn alerts into preparedness actions.** Build a Tableau dashboard with a national map, province and district filters, rainfall trends, and a ranked list for follow-up. Show the observation date, label observed deficits and predicted risk, and pair alert levels with proposed checks on crop conditions, fodder stocks, and water-point levels. Replay the 2023–24 season to show when those checks would have been triggered.

## Data sources

| Source | Use |
| --- | --- |
| [CHIRPS v3](https://chc.ucsb.edu/data/chirps3) | Monthly, dekadal, and pentadal gridded rainfall: Final for the historical baseline and case study; Preliminary for the latest month and for alert simulation. CC BY 4.0 |
| [geoBoundaries Zambia ADM2](https://www.geoboundaries.org/api/current/gbOpen/ZMB/ADM2/) | Fixed 2020 district boundaries from GRID3 and Zambia’s Office of the Surveyor General (116 districts; source updated January 2023). CC BY 4.0 |
| [geoBoundaries Zambia ADM1](https://www.geoboundaries.org/api/current/gbOpen/ZMB/ADM1/) | Province boundaries, joined to districts for the province filter |
| [FAO Zambia drought case study](https://www.fao.org/in-action/drought-portal/preparedness/vulnerability-and-impact-assessment/national-case-studies/zambia/) | Context on drought and documented agricultural impacts, including the national emergency declared on 29 February 2024 |
| [ReliefWeb API](https://apidoc.reliefweb.int/) | Drought situation reports, appeals, and assessments (requires an approved appname) |
| [ESA WorldCover](https://esa-worldcover.org/) | Cropland mask for cropland-weighted district rainfall |
| [HydroBASINS](https://www.hydrosheds.org/products/hydrobasins) | Upper Zambezi catchment above Lake Kariba, for a contextual water-supply rainfall series |
| [NOAA Niño 3.4 index](https://psl.noaa.gov/data/timeseries/monthly/NINO34/) | Optional extension predictor, reported separately from the rainfall-only model |
| Zambia Drought Management System (ZADMS) | Existing national drought monitoring tool, used as a reference point when comparing alerts |

### Data citation

- Climate Hazards Center Infrared Precipitation with Stations version 3 (CHIRPS3) Data Repository (2025). https://doi.org/10.15780/G2JQ0P. Data accessed on [DATE].
- Funk, C., et al. (2026). *Scientific Data* 13, 718. https://doi.org/10.1038/s41597-026-07096-4
- geoBoundaries, Zambia ADM1 and ADM2 (gbOpen). Source: GRID3 and Office of the Surveyor General, Zambia.

## Work plan

1. Download CHIRPS v3 rainfall and district boundaries. Verify usable rainfall coverage for all 116 districts across the historical baseline and the 2023–24 case study.
2. Aggregate rainfall by district and month in Python. Load it into PostgreSQL, check for duplicates and missing months, and calculate rolling three-month totals, historical percentiles, and deficit duration.
3. Scrape titles, publication dates, source URLs, and relevant text from public drought reports where automated access is permitted.
4. Train a supervised classifier to estimate whether next month’s rainfall will fall below the district’s historical 20th percentile for that calendar month. Account for CHIRPS release delays, test each season using only earlier seasons, and compare lead time, missed events, and false alerts with persistence and climatology baselines.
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

| Area | Tools |
| --- | --- |
| Raster and spatial processing | Python, xarray, rioxarray, geopandas, rasterstats (zonal statistics) |
| Storage and analytical queries | PostgreSQL (optionally PostGIS) |
| Report collection | ReliefWeb API (JSON), requests, BeautifulSoup |
| Modelling and evaluation | pandas, scikit-learn |
| Visualisation | Tableau |
| Version control and documentation | Git, GitHub |

Rainfall deficits are a measure of meteorological drought. Estimating district-level crop losses, livestock losses, water shortages, or food insecurity would require separate observations matched by district and season. Backtest performance will determine whether the risk flag adds value over the baseline.

## Limitations

- District rainfall does not capture water stress driven by rainfall upstream, such as Lake Kariba levels that depend on the upper Zambezi catchment. The catchment series is contextual only.
- CHIRPS is not validated here against Zambia Meteorological Department station records, which are not openly available.
- Most impact reports are national or provincial and give publication dates rather than impact onset dates, so the impact timeline is approximate.
- Neighbouring districts and dry years are strongly correlated, so the number of independent test events is much smaller than the number of district-months.
- If archived CHIRPS Preliminary data are unavailable for past seasons, the backtest uses Final data as a stand-in and its results are an optimistic upper bound.
- Current-season monitoring uses Preliminary data for the most recent month, which can change when the Final release is published.

## Repository structure

```
docs/          methodology and data notes
sql/           schema and analytical queries
src/           Python pipeline (download, aggregation, scraping, modelling)
notebooks/     exploration and evaluation
data/          local data, not committed (see data/README.md)
```

## Setup

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in database and ReliefWeb settings
pip install -e .        # makes the zdw package importable
```

## Running the pipeline

Stage 1 downloads the data and builds district rainfall tables. Every download is logged with its access date in `data/download_manifest.csv`. Each step can be re-run: files already downloaded are skipped.

```
python -m zdw.boundaries                                   # 116 districts, 10 provinces
python -m zdw.cropland                                     # WorldCover -> cropland fraction per 0.05° cell
python -m zdw.weights                                      # cell weights and cropland fallback per district
python -m zdw.chirps monthly --start 1981-01 --end 2026-10 # about 550 files
python -m zdw.chirps dekad   --start 1981-01 --end 2026-10
python -m zdw.chirps pentad  --start 1981-10 --end 2026-04 --rainy-season-only  # for dry spells; Oct-Apr only
python -m zdw.aggregate monthly                            # -> data/processed/district_monthly.csv
python -m zdw.aggregate dekad
python -m zdw.aggregate pentad
```

Run the tests with `pip install -r requirements-dev.txt` and then `pytest`.
