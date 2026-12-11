"""Cell weights for each district (methodology Section 1).

For every (district, cell) pair:

  coverage      share of the cell's area inside the district
  area_weight   coverage x cos(latitude), proportional to ground area
  crop_weight   area_weight x cropland fraction of the cell

Each district also gets the fallback decision for the cropland-weighted mean.

Usage:
  python -m zdw.weights    # needs districts.geojson and cropland_fraction.tif
"""

from __future__ import annotations

import logging

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

from . import config
from .grid import Grid, area_factor, coverage_fractions

log = logging.getLogger(__name__)
WEIGHTS_OUT = config.PROCESSED / "district_cell_weights.csv"
SUMMARY_OUT = config.PROCESSED / "district_cropland_summary.csv"


def cell_weights(districts: gpd.GeoDataFrame, grid: Grid, crop_frac: np.ndarray) -> pd.DataFrame:
    parts = []
    for did, geom in zip(districts["district_id"], districts.to_crs(4326).geometry):
        rows, cols, cov = coverage_fractions(grid, geom)
        if rows.size == 0:
            raise ValueError(f"district {did} has no cells in the grid")
        aw = cov * area_factor(grid.cell_center_lat(rows))
        cf = crop_frac[rows, cols].astype(float)
        parts.append(pd.DataFrame({
            "district_id": did, "row": rows, "col": cols, "coverage": cov,
            "area_weight": aw, "crop_fraction": cf,
            "crop_weight": aw * np.nan_to_num(cf, nan=0.0),
        }))
    return pd.concat(parts, ignore_index=True)


def effective_cells(weights: pd.Series) -> float:
    """(sum w)^2 / sum w^2: how many cells really carry the weight.

    Equals the number of cells when the weight is spread evenly; approaches 1
    when one cell takes nearly all of it. 0 if there is no weight at all.
    """
    total = weights.sum()
    sq = (weights ** 2).sum()
    return float(total * total / sq) if sq > 0 else 0.0


def fallback_summary(w: pd.DataFrame,
                     min_cells: int = config.FALLBACK_MIN_CROP_CELLS,
                     cell_min_frac: float = config.FALLBACK_CELL_MIN_CROP_FRACTION,
                     min_effective: float = config.FALLBACK_MIN_EFFECTIVE_CELLS) -> pd.DataFrame:
    """Apply the cropland fallback rule (methodology Section 1) to each district.

    Fall back to the area-weighted mean if fewer than min_cells cells have
    >= cell_min_frac cropland, or the cropland weight sits in fewer than
    min_effective effective cells. Cells count if any part of them lies in the
    district. cropland_share is reported for information only.
    """
    g = w.groupby("district_id")
    s = pd.DataFrame({
        "cropland_share": g["crop_weight"].sum() / g["area_weight"].sum(),
        "n_cells": g.size(),
        "n_crop_cells": w.assign(c=w["crop_fraction"] >= cell_min_frac).groupby("district_id")["c"].sum(),
        "n_effective_crop_cells": g["crop_weight"].apply(effective_cells),
        "n_cells_no_landcover": w.assign(m=w["crop_fraction"].isna()).groupby("district_id")["m"].sum(),
    })
    s["cropland_fallback"] = (s["n_crop_cells"] < min_cells) | (s["n_effective_crop_cells"] < min_effective)
    return s.reset_index()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    grid = Grid.from_bbox()
    districts = gpd.read_file(config.PROCESSED / "districts.geojson")
    with rasterio.open(config.PROCESSED / "cropland_fraction.tif") as src:
        if grid.offset_of(src.transform) != (0, 0) or src.shape != (grid.height, grid.width):
            raise ValueError("cropland_fraction.tif is not on the project grid; rebuild it")
        crop = src.read(1)
    w = cell_weights(districts, grid, crop)
    s = fallback_summary(w).merge(districts[["district_id", "district_name", "province"]], on="district_id")
    w.to_csv(WEIGHTS_OUT, index=False)
    s.to_csv(SUMMARY_OUT, index=False)
    fb = s[s["cropland_fallback"]]
    log.info("wrote %s and %s", WEIGHTS_OUT, SUMMARY_OUT)
    log.info("%d of %d districts fall back to the area-weighted mean%s", len(fb), len(s),
             (": " + ", ".join(fb["district_name"])) if len(fb) else "")
    if len(fb) != config.FALLBACK_REVIEWED_COUNT:
        log.warning("%d districts fall back, not the %d reviewed in docs/methodology.md "
                    "Section 1: review the list there before changing the code",
                    len(fb), config.FALLBACK_REVIEWED_COUNT)


if __name__ == "__main__":
    main()
