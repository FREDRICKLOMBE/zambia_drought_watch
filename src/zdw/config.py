"""Paths, source URLs and fixed parameters (see docs/methodology.md)."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(os.environ.get("ZDW_ROOT", Path(__file__).resolve().parents[2]))
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
REFERENCE = DATA / "reference"
MANIFEST = DATA / "download_manifest.csv"

# --- CHIRPS v3 (https://data.chc.ucsb.edu/products/CHIRPS/v3.0/) -------------
CHIRPS_BASE = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0"
# Final products (Africa subset, GeoTIFF)
CHIRPS_MONTHLY = CHIRPS_BASE + "/monthly/africa/tifs/chirps-v3.0.{year}.{month:02d}.tif"
CHIRPS_DEKAD = CHIRPS_BASE + "/dekads/africa/tifs/chirps-v3.0.{year}.{month:02d}.{dekad}.tif"
CHIRPS_PENTAD = CHIRPS_BASE + "/pentads/africa/tifs/chirps-v3.0.{year}.{month:02d}.{pentad}.tif"
# Daily final, ERA5-disaggregated ("rnl"), global cloud-optimised GeoTIFFs.
# Only the Zambia window is read, so the 20 MB global files are never downloaded.
CHIRPS_DAILY_COG = (
    CHIRPS_BASE + "/daily/final/rnl/cogs/{year}/chirps-v3.0.rnl.{year}.{month:02d}.{day:02d}.cog"
)
# Preliminary products (Africa subset). The archive starts in January 2025.
CHIRPS_PRELIM_PENTAD = (
    CHIRPS_BASE + "/prelim/pentads/africa/tifs/chirps-v3.0.{year}.{month:02d}.{pentad}.tif"
)
CHIRPS_PRELIM_DEKAD = (
    CHIRPS_BASE + "/prelim/dekads/africa/tifs/chirps-v3.0.{year}.{month:02d}.{dekad}.tif"
)
CHIRPS_FIRST_YEAR = 1981
CHIRPS_NODATA = -9999.0

# --- geoBoundaries ------------------------------------------------------------
GEOBOUNDARIES_API = "https://www.geoboundaries.org/api/current/gbOpen/ZMB/{level}/"
EXPECTED_DISTRICTS = 116
EXPECTED_PROVINCES = 10

# --- HydroBASINS (upper Zambezi catchment, methodology Section 1) -------------------
# Standard Africa layer, level 6 only (18 MB; the all-levels zip is 549 MB). HydroSHEDS licence.
HYDROBASINS_AFRICA_URL = "https://data.hydrosheds.org/file/hydrobasins/standard/hybas_af_lev06_v1c.zip"
HYDROBASINS_LEVEL = 6
# Kariba dam wall (lon, lat). The outlet is the main-stem basin there: of the basins within
# KARIBA_SEARCH_DEG of the wall, the one with the largest upstream area (UP_AREA). The Kafue
# joins about 1.5 degrees downstream, so it is outside the catchment.
KARIBA_DAM = (28.761, -16.522)
KARIBA_SEARCH_DEG = 0.15
# Plausible catchment area above Kariba (km2); a result outside it stops the run.
CATCHMENT_AREA_RANGE_KM2 = (500_000, 850_000)

# --- ESA WorldCover 2021 v200 -------------------------------------------------
WORLDCOVER_TILE = (
    "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
    "ESA_WorldCover_10m_2021_v200_{tile}_Map.tif"
)
WORLDCOVER_CROPLAND = 40
WORLDCOVER_NODATA = 0

# --- Grid ---------------------------------------------------------------------
GRID_RES = 0.05  # CHIRPS cell size in degrees
# Zambia's extent (about 21.99-33.71 E, 18.08-8.20 S), padded and snapped to the
# 0.05-degree CHIRPS grid. WorldCover tiles are 3 x 3 degrees, so the tile list
# below covers this box.
ZAMBIA_BBOX = (21.5, -18.5, 34.0, -8.0)  # west, south, east, north

# --- Cropland fallback rule (methodology Section 1) ---------------------------
FALLBACK_MIN_CROP_CELLS = 5  # fewer than 5 cells ...
FALLBACK_CELL_MIN_CROP_FRACTION = 0.01  # ... with at least 1% cropland, or
FALLBACK_MIN_EFFECTIVE_CELLS = 10.0  # cropland weight in fewer than 10 effective cells
# Number of districts falling back when the rule was reviewed (December 2026).
# A different count means an input or a limit changed: review before coding.
FALLBACK_REVIEWED_COUNT = 13

# --- Indicators (methodology Sections 2-3) -----------------------------------
INDICATOR_SERIES = "rain_agri_mm"  # agricultural series: cropland-weighted or fallback
AREA_SERIES = "rain_area_mm"  # whole-district series: pasture and water (Section 1)
# Operational base period (WMO normal). A window or dekad is in the base period
# when its calendar year is within these years; a season is in it when both of
# its years are (1991-92 to 2019-20).
BASE_FIRST_YEAR = 1991
BASE_LAST_YEAR = 2020
RAINY_MONTHS = (10, 11, 12, 1, 2, 3, 4)  # October to April, in season order
DEFICIT_PERCENTILE = 20.0
SPI_MAX_ZERO_SHARE = 0.20  # do not report SPI-3 above this share of zero totals
SPI_MIN_NONZERO = 10  # fewer non-zero base totals than this: no gamma fit
DEKAD_MIN_MEDIAN_MM = 5.0  # below this, report the dekadal deficit in mm
ONSET_DEKAD_MM = 25.0  # onset dekad: at least 25 mm ...
ONSET_FOLLOW_MM = 20.0  # ... and the next two dekads total at least 20 mm
ONSET_LAST_MONTH = 1  # search candidate dekads up to the end of January
DRY_PENTAD_MM = 5.0  # a pentad with less than 5 mm is dry

# --- Backtest (methodology Sections 4-6, 9) -----------------------------------
FIRST_TRAIN_SEASON = 1981  # 1981-82
FIRST_TEST_SEASON = 2001  # 2001-02; 20 training seasons before it
LAST_TEST_SEASON = 2025  # 2025-26
VALIDATION_SEASONS = 5  # last training seasons used to choose the cut-off
EARLY_FOLDS = (2001, 2005)  # reported separately (short training records)
CASE_STUDY_SEASON = 2023  # 2023-24
ALERT_ISSUE_DAY = 3  # alert for month T is issued on the 3rd of T
NATIONAL_DECLARATION = "2024-02-29"  # national drought emergency (FAO case study)
BOOTSTRAP_REPS = 2000
RANDOM_SEED = 20241

# --- Niño 3.4 extension (methodology Section 5) -------------------------------
# NOAA CPC monthly Niño 3.4 sea surface temperature (ERSSTv6), the monthly input
# to the Oceanic Niño Index. Only the TOTAL column (deg C) is used; anomalies are
# computed inside each backtest fold from training seasons only.
NINO34_URL = "https://www.cpc.ncep.noaa.gov/data/indices/detrend.nino34.ascii.txt"
# The alert for month T is issued on the 3rd of T. CPC publishes a month's
# value early in the following month, so T-1 may not be out yet: use T-2.
ENSO_LAG_MONTHS = 2
ENSO_CLIM_SEASONS = 30  # anomaly base: the latest 30 training seasons (or all, if fewer)
