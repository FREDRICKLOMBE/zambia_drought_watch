"""Cropland fraction of every 0.05-degree cell from ESA WorldCover 2021 v200.

WorldCover pixels are 1/12000 degree (about 10 m), so each 0.05-degree CHIRPS
cell holds exactly 600 x 600 pixels and the 3 x 3 degree tiles line up with the
CHIRPS grid. The fraction is computed by counting, with no resampling:

    cropland fraction = cropland pixels / valid pixels in the cell

Usage:
  python -m zdw.cropland          # downloads tiles, writes data/processed/cropland_fraction.tif
  python -m zdw.cropland --keep-tiles
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window

from . import config
from .grid import Grid, worldcover_tiles
from .manifest import NotFound, fetch, record

log = logging.getLogger(__name__)
TILE_DIR = config.RAW / "landcover"
OUT = config.PROCESSED / "cropland_fraction.tif"


def tile_fractions(src: rasterio.io.DatasetReader, cell_res: float = config.GRID_RES,
                   cropland: int = config.WORLDCOVER_CROPLAND,
                   nodata: int = config.WORLDCOVER_NODATA) -> tuple[np.ndarray, np.ndarray]:
    """Cropland and valid-pixel counts per cell for one tile, read in row strips."""
    px = src.transform.a
    n = round(cell_res / px)
    if abs(n * px - cell_res) > 1e-9 or abs(-src.transform.e - px) > 1e-12:
        raise ValueError(f"pixel size {px} does not divide the {cell_res}-degree cell")
    if src.width % n or src.height % n:
        raise ValueError("tile size is not a whole number of cells")
    rows, cols = src.height // n, src.width // n
    crop = np.zeros((rows, cols), dtype=np.int64)
    valid = np.zeros((rows, cols), dtype=np.int64)
    for r in range(rows):
        strip = src.read(1, window=Window(0, r * n, src.width, n))
        blocks = strip.reshape(n, cols, n)
        crop[r] = (blocks == cropland).sum(axis=(0, 2))
        valid[r] = (blocks != nodata).sum(axis=(0, 2))
    return crop, valid


def place(grid: Grid, src_transform, arr: np.ndarray, out: np.ndarray) -> None:
    """Add arr (in cell units, aligned to grid) into out where they overlap."""
    cell_transform = src_transform @ src_transform.scale(round(grid.res / src_transform.a))
    r0, c0 = grid.offset_of(cell_transform)
    r_lo, c_lo = max(r0, 0), max(c0, 0)
    r_hi, c_hi = min(r0 + arr.shape[0], grid.height), min(c0 + arr.shape[1], grid.width)
    if r_lo >= r_hi or c_lo >= c_hi:
        return
    out[r_lo:r_hi, c_lo:c_hi] += arr[r_lo - r0:r_hi - r0, c_lo - c0:c_hi - c0]


def build(tile_paths: list[Path], grid: Grid) -> np.ndarray:
    crop = np.zeros((grid.height, grid.width), dtype=np.int64)
    valid = np.zeros_like(crop)
    for p in tile_paths:
        with rasterio.open(p) as src:
            c, v = tile_fractions(src, grid.res)
            place(grid, src.transform, c, crop)
            place(grid, src.transform, v, valid)
    with np.errstate(invalid="ignore", divide="ignore"):
        frac = np.where(valid > 0, crop / valid, np.nan)
    return frac.astype("float32")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--keep-tiles", action="store_true", help="keep the ~3 GB of 10 m tiles")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    grid = Grid.from_bbox()
    paths = []
    for t in worldcover_tiles():
        url = config.WORLDCOVER_TILE.format(tile=t)
        dest = TILE_DIR / Path(url).name
        if not dest.exists():
            try:
                fetch(url, dest)
                record("ESA WorldCover 2021 v200", url, dest)
            except NotFound:
                log.warning("no WorldCover tile %s (no land in it?)", t)
                continue
        paths.append(dest)
    frac = build(paths, grid)
    missing = int(np.isnan(frac).sum())
    if missing:
        log.warning("%d grid cells have no WorldCover data", missing)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(OUT, "w", driver="GTiff", height=grid.height, width=grid.width, count=1,
                       dtype="float32", crs="EPSG:4326", transform=grid.transform,
                       nodata=np.nan, compress="deflate") as dst:
        dst.write(frac, 1)
    log.info("wrote %s", OUT)
    if not a.keep_tiles:
        for p in paths:
            p.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
