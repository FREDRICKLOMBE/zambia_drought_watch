# Zambia Drought Watch

## Problem statement

Zambia’s 2023–24 drought damaged maize crops, depleted pasture and livestock herds, and reduced water availability. Agricultural and water planners need to know which districts are unusually dry for the time of year, how long the deficits have persisted, and where to check crops, fodder stocks, and water sources first.

## Project idea and justification

Zambia Drought Watch will help agricultural and water planners identify rainfall deficits during the current growing season and evaluate whether earlier alerts could improve preparedness for future seasons. It will combine CHIRPS v3 rainfall estimates with fixed boundaries for all 116 districts in the selected dataset. Python will process the data, PostgreSQL will store district-month records and calculate rainfall indicators, and Tableau will show trends and priorities for field follow-up.

Supervised machine learning will use historical district rainfall to estimate whether the following month will fall below the district’s historical 20th percentile for that calendar month. The model will be tested season by season, each season predicted from earlier seasons only, against persistence and climatology baselines, using only rainfall data available at each simulated alert date.

Web scraping will collect titles, publication dates, source URLs, and relevant text from selected public drought reports where automated access is permitted. The reports will be checked against their original sources and used to document crop, livestock, pasture, and water impacts at the geographic scale and time period each report covers.

The detailed rules for thresholds, data versions, evaluation, alert levels, and report coding are recorded in [docs/methodology.md](docs/methodology.md).

## Objectives

- **Identify districts under rainfall stress.** Use the latest available CHIRPS estimates to compare each district’s rolling three-month rainfall total with its own historical totals for the same ending month (for windows ending in October and November, which fall mostly in the dry season, the season-to-date total is used instead; methodology Section 3). Map the severity and duration of deficits so field teams can prioritize checks on crops, pasture, and water sources.
- **Connect the 2023–24 drought to documented impacts.** Reconstruct when and where rainfall deficits emerged and persisted. Compare the timeline with published reports of maize losses, livestock deaths, pasture deterioration, and falling water levels. Record each report’s geographic coverage and reporting period.
- **Test whether earlier warnings are possible.** Evaluate a one-month-ahead flag for rainfall below the district’s historical 20th percentile for the target calendar month. Backtest season by season, training only on earlier seasons and using data available at each simulated alert date. Compare with persistence and climatology baselines and report lead time, missed events, and false alerts.
- **Turn alerts into preparedness actions.** Build a Tableau dashboard with a national map, province and district filters, rainfall trends, and a ranked list for follow-up. Show the observation date, label observed deficits and predicted risk, and pair alert levels with proposed checks on crop conditions, fodder stocks, and water-point levels. Replay the 2023–24 season to show when those checks would have been triggered.

## Data sources

| Source | Use |
| --- | --- |
| [CHIRPS v3](https://chc.ucsb.edu/data/chirps3) | Monthly, dekadal, and pentadal gridded rainfall: Final for the historical baseline and case study; Preliminary for the current season. Archived Preliminary data does not exist for past seasons, so the backtest and the 2023–24 replay use Final data as a stand-in (methodology Section 4). CC BY 4.0 |
| [geoBoundaries Zambia ADM2](https://www.geoboundaries.org/api/current/gbOpen/ZMB/ADM2/) | Fixed 2020 district boundaries from GRID3 and Zambia’s Office of the Surveyor General (116 districts; source updated January 2023). CC BY 4.0 |
| [geoBoundaries Zambia ADM1](https://www.geoboundaries.org/api/current/gbOpen/ZMB/ADM1/) | Province boundaries, joined to districts for the province filter |
| [FAO Zambia drought case study](https://www.fao.org/in-action/drought-portal/preparedness/vulnerability-and-impact-assessment/national-case-studies/zambia/) | Context on drought and documented agricultural impacts, including the national emergency declared on 29 February 2024 |
| [ReliefWeb API](https://apidoc.reliefweb.int/) | Drought situation reports, appeals, and assessments (requires an approved appname) |
| [ESA WorldCover](https://esa-worldcover.org/) | Cropland mask for cropland-weighted district rainfall |
| [HydroBASINS](https://www.hydrosheds.org/products/hydrobasins) | Upper Zambezi catchment above Lake Kariba, for a contextual water-supply rainfall series |
| [NOAA Niño 3.4 index](https://psl.noaa.gov/data/timeseries/monthly/NINO34/) | Optional extension predictor, reported separately from the rainfall-only model |
| Zambia Drought Management System (ZADMS) | Existing national drought monitoring tool, as a reference point. Not compared yet: its alert history is not openly available |

### Data citation

- Climate Hazards Center Infrared Precipitation with Stations version 3 (CHIRPS3) Data Repository (2025). https://doi.org/10.15780/G2JQ0P. Data accessed 9–12 December 2026 (Final), with Preliminary pentads updated through December 2026 (`data/download_manifest.csv` records every file and date).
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
| Raster and spatial processing | Python, rasterio, geopandas, shapely (exact cell-coverage weights in place of zonal statistics) |
| Storage and analytical queries | PostgreSQL (optionally PostGIS) |
| Report collection | ReliefWeb API (JSON) and requests. Report pages are not scraped: ReliefWeb's robots rules disallow automated search, so the API is used and report text is kept locally only (ReliefWeb terms) |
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
- The cropland map (ESA WorldCover) shows almost no cropland in Western Province, although the province is farmed. Agricultural alerts there, and in Livingstone and Lunga, use whole-district rainfall instead of cropland-weighted rainfall (methodology Section 1).

## Repository structure

```
docs/          methodology and data notes
sql/           schema and analytical queries
dbt/           data warehouse: staging, intermediate and mart models, with tests
src/           Python pipeline (download, aggregation, scraping, modelling)
data/          local data, not committed (see data/README.md)
```

## Setup

### Windows (recommended: Anaconda)

The geospatial libraries (GDAL, rasterio, geopandas) install most reliably from conda-forge. In **Anaconda Prompt**, or a VS Code terminal set to Command Prompt:

```
cd %USERPROFILE%\Documents
git clone https://github.com/FREDRICKLOMBE/zambia_drought_watch.git
cd zambia_drought_watch
conda create -n zdw -c conda-forge python=3.12 geopandas rasterio shapely pandas numpy scipy scikit-learn requests psycopg2 python-dotenv pytest pyyaml git
conda activate zdw
pip install -e .
copy .env.example .env
```

### macOS and Linux

```
git clone https://github.com/FREDRICKLOMBE/zambia_drought_watch.git
cd zambia_drought_watch
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pip install -e .
cp .env.example .env
```

`pip install -e .` makes the `zdw` package importable and picks up code changes after `git pull` without reinstalling. Fill in `.env` (database and ReliefWeb settings) before the later stages. Stage 1 does not need it.

### Check the setup

```
pytest
```

All tests should pass. They use small synthetic data and need no internet. GitHub runs them, and checks that the dbt project parses, on every push and pull request (`.github/workflows/tests.yml`).

Tested with Python 3.12–3.13, pandas 3.0–3.1, numpy 2.5, geopandas 1.2, rasterio 1.5, scikit-learn 1.9–1.10, dbt-core 1.12 and PostgreSQL 16 (December 2026). `requirements.txt` keeps each package within the major version tested.

## Running the pipeline

### Stage 1: download data and build district rainfall tables

Run each step from the project folder with the environment active (`conda activate zdw` or `source .venv/bin/activate`). Run the steps in this order, because each uses the output of the steps before it.

| # | Command | What it does | Output (in `data/`) | Download |
| --- | --- | --- | --- | --- |
| 1 | `python -m zdw.boundaries` | Downloads district and province boundaries, assigns each district a province, checks there are 116 districts in 10 provinces | `processed/districts.geojson` | < 50 MB |
| 2 | `python -m zdw.cropland` | Downloads 25 WorldCover tiles and counts cropland pixels in each 0.05° cell. The tiles are deleted afterwards (keep them with `--keep-tiles`) | `processed/cropland_fraction.tif` | about 3 GB, temporary |
| 3 | `python -m zdw.weights` | Works out how much of each cell lies in each district, and applies the cropland fallback rule | `processed/district_cell_weights.csv`, `processed/district_cropland_summary.csv` | none |
| 4 | `python -m zdw.chirps monthly --start 1981-01 --end 2026-10` | Monthly rainfall, Final | `raw/chirps/monthly/` (550 files) | about 3 GB |
| 5 | `python -m zdw.chirps dekad --start 1981-01 --end 2026-10` | Dekadal (10-day) rainfall, Final | `raw/chirps/dekad/` (1,650 files) | about 7 GB |
| 6 | `python -m zdw.chirps pentad --start 1981-10 --end 2026-04 --rainy-season-only` | Pentadal (5-day) rainfall for dry spells, October–April only | `raw/chirps/pentad/` (1,890 files) | about 7 GB |
| 7 | `python -m zdw.aggregate monthly` | District means for every month | `processed/district_monthly.csv` | none |
| 8 | `python -m zdw.aggregate dekad` | District means for every dekad | `processed/district_dekad.csv` | none |
| 9 | `python -m zdw.aggregate pentad` | District means for every rainy-season pentad | `processed/district_pentad.csv` | none |

The download sizes are what is transferred. Only the Zambia window of each CHIRPS file is kept on disk, so the saved files are much smaller.

**End dates.** `2026-10` was the last month of Final data when this was written. Final data for a month is usually published in the third week of the following month. Check the [CHIRPS v3 folder](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/africa/tifs/) for the latest month and use it as `--end`. Pentads stop at April, the end of the last complete rainy season.

**Interrupted downloads.** Every download step can be stopped and run again. Files already downloaded are skipped. A file is saved under a temporary `.part.tif` name and renamed only when complete, so an interruption never leaves a broken file under its real name. The next run replaces any leftover `.part.tif`, and the aggregation steps ignore them.

**Download log.** Every download is recorded with its URL, size, checksum, and access date in `data/download_manifest.csv`. Commit this file after each download session: it gives the access date the CHIRPS citation asks for.

### Checks after Stage 1

| Step | What to look for |
| --- | --- |
| `zdw.boundaries` | `116 districts in 10 provinces`. Review any warning about districts with less than 90% of their area inside their province |
| `zdw.weights` | The line `13 of 116 districts fall back to the area-weighted mean`, listing 11 Western Province districts plus Livingstone and Lunga (see `docs/methodology.md` Section 1, "Fallback review"). A different number means the cropland map, boundaries, or limits changed: review the list before changing the code |
| `zdw.chirps` | The final line should show `'missing': 0` |
| `zdw.aggregate` | The row counts below, and no warning about district-periods with rainfall data for less than 95% of their area |

Expected row counts, with 116 districts and the end dates above:

| File | Periods | Rows |
| --- | --- | --- |
| `district_monthly.csv` | 550 | 63,800 |
| `district_dekad.csv` | 1,650 | 191,400 |
| `district_pentad.csv` | 1,890 | 219,240 |

### Adding new data later

Run the download for the new months only, then re-run the aggregation for that product. For example, once November 2026 is published:

```
python -m zdw.chirps monthly --start 2026-11 --end 2026-11
python -m zdw.chirps dekad --start 2026-11 --end 2026-11
python -m zdw.chirps pentad --start 2026-11 --end 2026-11 --rainy-season-only
python -m zdw.aggregate monthly
python -m zdw.aggregate dekad
python -m zdw.aggregate pentad
```

The aggregation steps rebuild each table from all downloaded files, so there is nothing to merge by hand.

### Keeping the current season up to date (Preliminary data)

Final data arrives about three weeks after each month ends. To monitor the season in between, download the Preliminary pentads too. They are published two days after each pentad (the 2nd, 7th, 12th, 17th, 22nd and 27th of the month). For example, on 15 December 2026:

```
python -m zdw.chirps monthly --start 2026-11 --end 2026-12
python -m zdw.chirps dekad --start 2026-11 --end 2026-12
python -m zdw.chirps pentad --start 2026-10 --end 2026-12 --rainy-season-only
python -m zdw.chirps prelim-pentad --start 2026-10 --end 2026-12
python -m zdw.aggregate monthly
python -m zdw.aggregate dekad
python -m zdw.aggregate pentad
python -m zdw.aggregate prelim-pentad
```

Files that are not published yet are logged as `not published (yet)` and counted as `missing`; that is expected for the latest weeks. Run the same commands again later: files you already have are skipped.

`python -m zdw.indicators` and `python -m zdw.db load` then use Final data wherever it exists and fill the rest from the Preliminary pentads (`src/zdw/current.py`, methodology Section 4). A month gets a monthly value only when all six of its pentads are in, so the month in progress shows up in the dekad table but not yet in the alerts. Every row is labelled `final` or `preliminary` in `data_version`. When the Final files for a month arrive, run the commands again and the Preliminary rows are replaced.

The backtest and the 2023–24 replay use Final data only and are not affected.

### Stage 2: indicators and PostgreSQL

Stage 2 computes the drought indicators of `docs/methodology.md` Section 3 in Python, loads all tables into PostgreSQL, and recomputes the core indicators in SQL as a check.

**Database settings.** In `.env`, set `POSTGRES_USER` and `POSTGRES_PASSWORD` to a PostgreSQL user that may create databases (on Windows, the `postgres` user and the password chosen during installation). Leave `POSTGRES_DB=zambia_drought_watch`: `init` creates the database if it does not exist.

| # | Command | What it does | Output |
| --- | --- | --- | --- |
| 1 | `python -m zdw.indicators` | Computes the monthly indicators, the dekadal deficit, and season onset, with the 1991–2020 base period, then the monthly indicators again from whole-district rainfall for pasture and water. Logs how often each working limit was hit | `processed/indicators_monthly.csv`, `processed/indicators_monthly_area.csv`, `processed/indicators_dekad.csv`, `processed/onset_seasons.csv`, `processed/indicator_limits.csv` |
| 2 | `python -m zdw.db init` | Creates the database (if needed), the `zdw` schema, tables (`sql/schema.sql`), and SQL views (`sql/indicators.sql`). Safe to re-run | database `zambia_drought_watch` |
| 3 | `python -m zdw.db load` | Replaces every table's contents with the CSVs in `data/processed/`, in one transaction | 7 tables |
| 4 | `python -m zdw.db check` | Compares the SQL views (rolling totals, P20 thresholds, percentile ranks, deficit duration) with the Python results for every district-month | `SQL and Python indicators agree` |

Expected row counts with data to October 2026: `indicators_monthly` 37,120 (116 districts × 320 rainy-season months), `indicators_dekad` 111,360, `onset_seasons` 5,336, and the rainfall tables as in Stage 1.

**Using the database.** `sql/queries.sql` has example analyses: districts below P20 in the latest month, the 2023–24 season by province, the longest deficit runs, how February 2024 ranks, and onset dates. Run them in pgAdmin or `psql`. The view `zdw.v_district_month` joins the indicators with district names and is the easiest table to connect from Tableau.

After new data arrives, re-run Stage 1's aggregation steps, then all four Stage 2 steps. If your database was created before December 2026, `python -m zdw.db init` adds the newer columns and tables (`data_version`, the pasture-and-water indicators, the catchment series); it is safe to re-run.

### Stage 3: backtest and 2023–24 replay

Stage 3 tests whether a one-month-ahead risk flag could have warned earlier (`docs/methodology.md` Sections 4–6 and 9). It needs the Stage 1 tables only.

| # | Command | What it does | Output |
| --- | --- | --- | --- |
| 1 | `python -m zdw.backtest` | For each test season from 2001–02 to 2025–26: recomputes every indicator from the earlier seasons only, trains the classifier, chooses its cut-off on the last 5 training seasons, and predicts the season with the model, persistence, and climatology. Then evaluates everything and replays 2023–24. About 3–10 minutes | `processed/backtest_predictions.csv`, `backtest_folds.csv`, `backtest_metrics.csv`, `backtest_reliability.csv`, `replay_2023_24.csv`, `replay_lead_times.csv`, `backtest_summary.md` |
| 2 | `python -m zdw.indicators` | Re-creates the indicators with the columns Stage 3 added (P10 threshold, December–February dry spell). Needed once if you ran Stage 2 before Stage 3 | `processed/indicators_monthly.csv` |
| 3 | `python -m zdw.db init` then `python -m zdw.db load` | Adds the new columns and tables, and loads the indicators, backtest, and replay | tables `zdw.backtest_predictions`, `zdw.replay_2023_24`; view `zdw.v_replay_2023_24` |

`python -m zdw.evaluate` re-runs only the evaluation and replay from an existing `backtest_predictions.csv`.

**Niño 3.4 extension (optional).** Download the index, then run the core model with two variants: one adding district location, and one adding location and Niño 3.4. About twice as long as the core run.

```
python -m zdw.enso
python -m zdw.backtest --models rainfall,location,enso
```

Outputs: `processed/nino34_monthly.csv`, `backtest_predictions_<variant>.csv`, `backtest_metrics_<variant>.csv`, `replay_2023_24_<variant>.csv`, and `backtest_model_comparison.md`, which compares all three. The results of the first run are in `docs/results/stage3b_enso.md`.

Read `data/processed/backtest_summary.md` first: it states whether the model beats the baselines and how far ahead of the national declaration each alert level came. The results of the first run are in `docs/results/stage3_backtest.md`.

The alert levels use observed rainfall only (methodology Section 7); the model risk and the Niño 3.4 anomaly appear beside them as context. To rebuild the replay without retraining (a few seconds), run `python -m zdw.evaluate`. It adds the ENSO context when `nino34_monthly.csv` exists (`python -m zdw.enso`).

**Preliminary data (optional).** Results are an optimistic upper bound because Final data stands in for Preliminary (Section 4). To use the archived Preliminary pentads for the 2025–26 season:

```
python -m zdw.chirps prelim-pentad --start 2025-09 --end 2026-03
python -m zdw.aggregate prelim-pentad
python -m zdw.backtest
```

### Stage 4: impact reports

The reports are found by hand and listed in `data/reference/impact_reports.csv` (methodology Section 8). `docs/report_coding.md` explains every column, the two ReliefWeb searches to use, and how to code each report. After editing the list, check it:

```
python -m zdw.reports check
```

Errors must be fixed. Warnings show what is left to do, such as reports not coded yet.

With a ReliefWeb appname in `.env` (`RELIEFWEB_APPNAME`), the searches and the report text can come from the API: `python -m zdw.reliefweb search` compares both saved searches with the list, and `python -m zdw.reliefweb fetch` saves each included report's text to `data/raw/reliefweb/reports/` for checking. See `docs/report_coding.md`.

Then build the impact timeline and the report lead times (methodology Section 9). This needs `replay_lead_times.csv` from `python -m zdw.evaluate`:

```
python -m zdw.timeline
```

It writes `report_timeline.csv`, `report_lead_times.csv` and `report_timeline_summary.md` to `data/processed/`. Rows still marked `coder = Claude (draft)` are left out until a person has checked them. To see provisional numbers before then, run `python -m zdw.timeline --include-drafts`; the summary is then marked provisional.

To see when and where the 2023–24 deficits emerged and compare them, sector by sector, with the checked impact reports (crops, food security, livestock, pasture, water; methodology Section 8), run `python -m zdw.impacts`. It writes `deficit_districts_2023_24.csv`, `deficit_provinces_2023_24.csv`, `impact_sectors_2023_24.csv` and `impact_sectors_2023_24.md` to `data/processed/`; run `python -m zdw.catchment series` first so water reports are also compared with the Upper Zambezi catchment. Results: `docs/results/stage5b_impacts.md`.

To follow one district through the 2023–24 season for a demo (its monthly alerts, triggers, field checks and the reports that name it), run `python -m zdw.demo --district Kalabo` after `zdw.impacts`. It writes `data/processed/demo_kalabo.md`; the committed copy is `docs/demo_kalabo.md`.

To score the 2023–24 replay against the 84 districts the government declared drought-affected (methodology Section 8), run `python -m zdw.validation`. It writes `validation_2023_24.csv` and `validation_summary.md` to `data/processed/`.

### Upper Zambezi catchment (water-supply context)

Rainfall upstream of Lake Kariba, most of it outside Zambia, as context for water checks (methodology Section 1). It needs two downloads: HydroBASINS for Africa at level 6 (one 18 MB zip; free under the HydroSHEDS licence) and CHIRPS monthly for the catchment's box (253 rainy-season months from October 1990 to October 2026, 3.6–5.6 MB each, about 1.2 GB in all). Only the catchment's box of each CHIRPS file is kept on disk, so the saved files are much smaller.

```
python -m zdw.catchment boundary
python -m zdw.catchment download --start 1990-10 --end 2026-10
python -m zdw.catchment series
```

`boundary` logs the catchment's area and stops if it is not plausible. Then run `python -m zdw.db init`, `python -m zdw.db load` and `python -m zdw.warehouse all` to add it to the dashboard files. To extend it later, run `download` with a new `--end`, then `series`.

### Stage 3c: a simple ENSO-informed model

`python -m zdw.stage3c` runs the pre-registered test in methodology Section 6 ("Stage 3c plan"): two logistic regressions, with and without Niño 3.4, on the same folds as Stage 3. It takes about two minutes and writes `data/processed/stage3c_*.csv`. The result is in `docs/results/stage3c_enso_logistic.md`: no skill over climatology in December–March.

### Stage 5: data warehouse and dashboard files

The warehouse is a dbt project in `dbt/`, on top of the PostgreSQL tables from `python -m zdw.db load`. It has three layers, each in its own schema:

| Layer | Schema | What it holds |
| --- | --- | --- |
| Staging | `zdw_staging` | One view per loaded table, with consistent names and types |
| Intermediate | `zdw_intermediate` | Niño 3.4 anomalies, and the alert level for every district and month of every season |
| Marts | `zdw_marts` | Dashboard-ready tables: districts, monthly conditions, alert levels, the ranked follow-up list with field checks, validation against the declared districts, dekad rainfall, onset, reports, lead times, backtest skill, and the 2023–24 timeline, deficit emergence and impacts by sector |

dbt comes with `requirements.txt`. If you installed the requirements before this stage, run `pip install -r requirements.txt` again in the `zdw` environment. Then, after `python -m zdw.db load` (and `python -m zdw.timeline` and `python -m zdw.impacts` for the report tables):

```
python -m zdw.warehouse build
python -m zdw.warehouse export
```

`build` runs every dbt model and test. The tests check, among other things, that the SQL alert levels match the Python replay exactly. `export` writes each mart to `data/tableau/` as a CSV, with the district boundaries as `districts.geojson`, because Tableau Public cannot connect to PostgreSQL. `docs/dashboard.md` explains the files and how to connect them in Tableau Public.

Tableau Public publishes the data behind every dashboard. Publish only after the report rows are checked: `report_timeline.csv` marks unchecked rows with `is_draft = TRUE`.

### Getting code updates

```
git pull
pytest
```

No reinstall is needed after `git pull`, unless `requirements.txt` changed.
