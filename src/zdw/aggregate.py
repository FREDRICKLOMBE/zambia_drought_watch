"""District rainfall from the clipped CHIRPS rasters (methodology Section 1).

For each district and time step, three values in mm:

  rain_area_mm   area-weighted mean over the whole district (water and pasture)
  rain_crop_mm   cropland-weighted mean
  rain_agri_mm   the value for agricultural alerts: rain_crop_mm, or
                 rain_area_mm where cropland_fallback is true

Cells with no data are left out and the weights are renormalised;
valid_share records the share of the district's area weight with data.

Usage:
  python -m zdw.aggregate monthly     # -> data/processed/district_monthly.csv
  python -m zdw.aggregate dekad
  python -m zdw.aggregate pentad
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

from . import config
from .chirps import OUT_DIR as CHIRPS_DIR
from .grid import Grid

log = logging.getLogger(__name__)
VERSION = {"monthly": "final", "dekad": "final", "pentad": "final", "daily": "final",
           "prelim-pentad": "preliminary", "prelim-dekad": "preliminary"}


class Aggregator:
    """Sparse weighted means: one pass per raster over the district cells."""

    def __init__(self, weights: pd.DataFrame, summary: pd.DataFrame, grid: Grid):
        self.grid = grid
        ids = summary["district_id"].tolist()
        self.ids = ids
        pos = {d: i for i, d in enumerate(ids)}
        mapped = weights["district_id"].map(pos)
        if mapped.isna().any():
            raise ValueError("weights contain districts missing from the summary")
        self.d_idx = mapped.to_numpy(dtype=np.int64)
        self.flat = (weights["row"].to_numpy() * grid.width + weights["col"].to_numpy())
        self.aw = weights["area_weight"].to_numpy(float)
        self.cw = weights["crop_weight"].to_numpy(float)
        self.n = len(ids)
        self.aw_total = np.bincount(self.d_idx, self.aw, self.n)
        self.fallback = summary.set_index("district_id").loc[ids, "cropland_fallback"].to_numpy(bool)

    def means(self, data: np.ndarray, nodata: float = config.CHIRPS_NODATA) -> pd.DataFrame:
        if data.shape != (self.grid.height, self.grid.width):
            raise ValueError(f"raster shape {data.shape} is not the project grid")
        v = data.ravel()[self.flat].astype(float)
        ok = np.isfinite(v) & (v != nodata) & (v >= 0)
        v = np.where(ok, v, 0.0)
        aw_ok = np.bincount(self.d_idx, self.aw * ok, self.n)
        cw_ok = np.bincount(self.d_idx, self.cw * ok, self.n)
        with np.errstate(invalid="ignore", divide="ignore"):
            area = np.bincount(self.d_idx, self.aw * v, self.n) / aw_ok
            crop = np.bincount(self.d_idx, self.cw * v, self.n) / cw_ok
            valid = aw_ok / self.aw_total
        area[aw_ok == 0] = np.nan
        crop[cw_ok == 0] = np.nan
        agri = np.where(self.fallback, area, crop)
        return pd.DataFrame({"district_id": self.ids, "rain_area_mm": area,
                             "rain_crop_mm": crop, "rain_agri_mm": agri,
                             "cropland_fallback": self.fallback, "valid_share": valid})


def period_of(path: Path, product: str) -> str:
    stem = path.name.removesuffix(".tif")
    prefix = f"chirps-v3.0.{product}."
    if not stem.startswith(prefix) or stem.endswith(".part"):
        raise ValueError(f"unexpected file name {path.name}")
    return stem[len(prefix):]


def rainfall_files(folder: Path, product: str) -> list[Path]:
    """Finished rasters for a product, leaving out *.part.tif left by an interrupted download."""
    prefix = f"chirps-v3.0.{product}."
    files = sorted(p for p in folder.glob(prefix + "*.tif") if not p.name.endswith(".part.tif"))
    partial = sorted(folder.glob("*.part.tif"))
    if partial:
        log.warning("ignoring %d unfinished download(s) in %s; re-run zdw.chirps to replace them",
                    len(partial), folder)
    return files


def run(product: str, files: list[Path], agg: Aggregator) -> pd.DataFrame:
    frames = []
    for p in sorted(files):
        with rasterio.open(p) as src:
            if agg.grid.offset_of(src.transform) != (0, 0):
                raise ValueError(f"{p.name} is not on the project grid")
            df = agg.means(src.read(1))
        df.insert(1, "period", period_of(p, product))
        frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    out.insert(2, "product", product)
    out.insert(3, "version", VERSION[product])
    return out


def check(out: pd.DataFrame, n_districts: int) -> None:
    """Methodology work plan step 1-2: every district, every period, no duplicates."""
    dup = out.duplicated(["district_id", "period"]).sum()
    if dup:
        raise ValueError(f"{dup} duplicate district-periods")
    per = out.groupby("period")["district_id"].nunique()
    short = per[per != n_districts]
    if len(short):
        raise ValueError(f"periods without all {n_districts} districts: {list(short.index[:5])}")
    low = out[out["valid_share"] < 0.95]
    if len(low):
        log.warning("%d district-periods have rainfall data for < 95%% of their area", len(low))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("product", choices=list(VERSION))
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    grid = Grid.from_bbox()
    w = pd.read_csv(config.PROCESSED / "district_cell_weights.csv")
    s = pd.read_csv(config.PROCESSED / "district_cropland_summary.csv")
    files = rainfall_files(CHIRPS_DIR / a.product, a.product)
    if not files:
        raise SystemExit(f"no files in {CHIRPS_DIR / a.product}; run zdw.chirps first")
    out = run(a.product, files, Aggregator(w, s, grid))
    out = out.merge(s[["district_id", "district_name", "province"]], on="district_id")
    check(out, len(s))
    dest = config.PROCESSED / f"district_{a.product.replace('-', '_')}.csv"
    out.to_csv(dest, index=False, float_format="%.3f")
    log.info("wrote %s: %d rows, %d periods", dest, len(out), out["period"].nunique())


if __name__ == "__main__":
    main()
