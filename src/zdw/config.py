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
