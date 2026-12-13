# Data

Files in this folder are downloaded or generated locally and are not committed (see `.gitignore`). CHIRPS rasters and database dumps are too large for GitHub. The exceptions are `reference/` and `download_manifest.csv`.

| Subfolder | Contents | Source |
| --- | --- | --- |
| `raw/chirps/<product>/` | CHIRPS v3 files clipped to the Zambia box (21.5–34.0 E, 18.5–8.0 S) on the 0.05° grid: `monthly`, `dekad`, `pentad` (October–April only, for dry spells), `prelim-pentad`, `prelim-dekad`. A `daily` product (Final, ERA5-disaggregated `rnl`) is available in the code but not used by the methodology | https://data.chc.ucsb.edu/products/CHIRPS/v3.0/ |
| `raw/boundaries/` | geoBoundaries Zambia ADM1 and ADM2 GeoJSON | https://www.geoboundaries.org/api/current/gbOpen/ZMB/ |
| `raw/enso/` | NOAA CPC monthly Niño 3.4 (`detrend.nino34.ascii.txt`), for the optional ENSO model | https://www.cpc.ncep.noaa.gov/data/indices/ |
| `raw/landcover/` | ESA WorldCover 2021 v200 tiles (25 tiles, about 3 GB; deleted after use unless `--keep-tiles`) | https://esa-worldcover.org/ |
| `raw/reports/` | ReliefWeb API responses (JSON) and other permitted report sources | https://apidoc.reliefweb.int/ |
| `reference/` | District name crosswalk, the drought-declared district list, and the impact report list `impact_reports.csv` (**committed**, because they are built by hand and cannot be regenerated). The report list holds only citation details and the coder's own notes, never report text | Built by hand |
| `processed/` | Stage 1: `districts.geojson`, `cropland_fraction.tif`, `district_cell_weights.csv`, `district_cropland_summary.csv`, `district_<product>.csv` rainfall tables. Stage 2: `indicators_monthly.csv`, `indicators_dekad.csv`, `onset_seasons.csv`, `indicator_limits.csv`. All are loaded into PostgreSQL by `python -m zdw.db load` | Pipeline output |

Record the access date for every download, because the CHIRPS citation asks for it and Preliminary files are revised. The download scripts do this automatically in `download_manifest.csv` (URL, local path, size, SHA-256, and UTC access time).

## Notes on the sources (checked December 2026)

- **CHIRPS v3 Preliminary archive:** the Africa Preliminary pentads start in January 2025, and only a few Preliminary dekads are kept. Earlier backtest seasons must use Final data as a stand-in (methodology Section 4).
- **CHIRPS v3 daily:** the CHC describes daily values as derived from pentads, not as an independent daily product. Each pentad total is split across its days using ERA5 (`rnl`, from 1981) or IMERG (`sat`, from 1998). When the helper dataset shows no rain but CHIRPS does, the total is spread evenly over the days, which can create runs of wet days that are an artefact. For that reason the dry-spell indicator uses Final pentads instead (methodology Section 3).
- **geoBoundaries ADM1** comes from the Zambia Data Hub and **ADM2** from GRID3 and the Office of the Surveyor General, so their edges may not match exactly.
