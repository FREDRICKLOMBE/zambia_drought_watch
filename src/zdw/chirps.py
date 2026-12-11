"""Download CHIRPS v3 rainfall and keep only the Zambia window.

Products (methodology Sections 3-4):

  monthly          Final, Africa monthly GeoTIFFs
  dekad            Final, Africa dekadal GeoTIFFs (dekads 1-3 of each month)
  pentad           Final, Africa pentadal GeoTIFFs (pentads 1-6), for dry spells
  daily            Final, ERA5-disaggregated ("rnl") global COGs, read remotely
                   (available, but the methodology uses pentads instead)
  prelim-pentad    Preliminary, Africa pentads (archive starts January 2025)
  prelim-dekad     Preliminary, Africa dekads

Each file is clipped to the Zambia box (config.ZAMBIA_BBOX) on the 0.05-degree
grid and saved as a compressed GeoTIFF under data/raw/chirps/<product>/.
Existing files are skipped, so the command can be re-run to resume.

--rainy-season-only skips May to September, which the dry-spell indicator
never uses (methodology Section 3).

Usage:
  python -m zdw.chirps monthly --start 1981-01 --end 2026-10
  python -m zdw.chirps pentad --start 1981-10 --end 2026-04 --rainy-season-only
"""

from __future__ import annotations

import argparse
import calendar
import logging
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window

from . import config
from .grid import Grid
from .manifest import NotFound, fetch, record

log = logging.getLogger(__name__)
OUT_DIR = config.RAW / "chirps"


@dataclass(frozen=True)
class Item:
    product: str
    period: str  # YYYY-MM, YYYY-MM-D (dekad/pentad number) or YYYY-MM-DD
    url: str

    @property
    def filename(self) -> str:
        return f"chirps-v3.0.{self.product}.{self.period}.tif"


def months(start: str, end: str):
    y, m = map(int, start.split("-"))
    ey, em = map(int, end.split("-"))
    while (y, m) <= (ey, em):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


RAINY_MONTHS = {10, 11, 12, 1, 2, 3, 4}


def items(product: str, start: str, end: str, rainy_season_only: bool = False) -> list[Item]:
    out = []
    for y, m in months(start, end):
        if rainy_season_only and m not in RAINY_MONTHS:
            continue
        if product == "monthly":
            out.append(Item(product, f"{y}-{m:02d}", config.CHIRPS_MONTHLY.format(year=y, month=m)))
        elif product in ("dekad", "prelim-dekad"):
            tpl = config.CHIRPS_DEKAD if product == "dekad" else config.CHIRPS_PRELIM_DEKAD
            for k in (1, 2, 3):
                out.append(Item(product, f"{y}-{m:02d}-{k}", tpl.format(year=y, month=m, dekad=k)))
        elif product == "pentad":
            for k in range(1, 7):
                out.append(Item(product, f"{y}-{m:02d}-{k}",
                                config.CHIRPS_PENTAD.format(year=y, month=m, pentad=k)))
        elif product == "prelim-pentad":
            for k in range(1, 7):
                out.append(Item(product, f"{y}-{m:02d}-{k}",
                                config.CHIRPS_PRELIM_PENTAD.format(year=y, month=m, pentad=k)))
        elif product == "daily":
            for d in range(1, calendar.monthrange(y, m)[1] + 1):
                out.append(Item(product, date(y, m, d).isoformat(),
                                config.CHIRPS_DAILY_COG.format(year=y, month=m, day=d)))
        else:
            raise ValueError(f"unknown product {product}")
    return out


def clip_to_grid(src: rasterio.io.DatasetReader, grid: Grid) -> tuple[np.ndarray, dict]:
    """Read the grid's window from src. Fails if the cells do not line up.

    CHIRPS stores its cell size in single precision (0.05000000074505806), so
    the window offset is rounded to the nearest cell, not floored. Flooring
    picks the cell one to the west once the tiny excess adds up over ~800 cells.
    """
    t = src.transform
    col_off = round((grid.west - t.c) / t.a)
    row_off = round((t.f - grid.north) / -t.e)
    win = Window(col_off, row_off, grid.width, grid.height)
    if (col_off < 0 or row_off < 0 or col_off + grid.width > src.width
            or row_off + grid.height > src.height):
        raise ValueError("the Zambia grid is not inside this raster")
    data = src.read(1, window=win, out_dtype="float32")
    transform = src.window_transform(win)
    if grid.offset_of(transform) != (0, 0):  # raises if misaligned or a different cell size
        raise ValueError("clipped window does not start at the grid origin")
    if data.shape != (grid.height, grid.width):
        raise ValueError(f"clipped shape {data.shape} != grid {(grid.height, grid.width)}")
    nod = src.nodata
    if nod is not None and nod != config.CHIRPS_NODATA:
        data[data == nod] = config.CHIRPS_NODATA
    data[~np.isfinite(data)] = config.CHIRPS_NODATA
    profile = dict(driver="GTiff", height=grid.height, width=grid.width, count=1,
                   dtype="float32", crs="EPSG:4326", transform=grid.transform,
                   nodata=config.CHIRPS_NODATA, compress="deflate", predictor=3,
                   tiled=False)
    return data, profile


def write(path: Path, data: np.ndarray, profile: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part.tif")
    with rasterio.open(tmp, "w", **profile) as dst:
        dst.write(data, 1)
    tmp.replace(path)


def get(item: Item, grid: Grid, out_dir: Path = OUT_DIR) -> str:
    """Fetch one item. Returns 'ok', 'skip' (already have it) or 'missing'."""
    dest = out_dir / item.product / item.filename
    if dest.exists():
        return "skip"
    dest.with_suffix(".part.tif").unlink(missing_ok=True)  # left by an interrupted run
    try:
        if item.product == "daily":
            # Cloud-optimised: read only the Zambia window over HTTP range requests.
            with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                              GDAL_HTTP_MAX_RETRY="3", GDAL_HTTP_RETRY_DELAY="5"):
                try:
                    with rasterio.open("/vsicurl/" + item.url) as src:
                        data, profile = clip_to_grid(src, grid)
                except rasterio.errors.RasterioIOError as e:
                    if "404" in str(e) or "No such file" in str(e) or "does not exist" in str(e):
                        raise NotFound(item.url) from e
                    raise
        else:
            with tempfile.TemporaryDirectory() as td:
                tmp = fetch(item.url, Path(td) / "src.tif")
                with rasterio.open(tmp) as src:
                    data, profile = clip_to_grid(src, grid)
        write(dest, data, profile)
    except NotFound:
        log.info("not published (yet): %s", item.url)
        return "missing"
    record(f"CHIRPS v3 {item.product}", item.url, dest, "clipped to Zambia box")
    return "ok"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("product", choices=["monthly", "dekad", "pentad", "daily", "prelim-pentad", "prelim-dekad"])
    ap.add_argument("--start", required=True, help="first month, YYYY-MM")
    ap.add_argument("--end", required=True, help="last month, YYYY-MM")
    ap.add_argument("--rainy-season-only", action="store_true",
                    help="skip May to September (not used by the dry-spell indicator)")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    grid = Grid.from_bbox()
    todo = items(a.product, a.start, a.end, a.rainy_season_only)
    counts = {"ok": 0, "skip": 0, "missing": 0}
    for i, it in enumerate(todo, 1):
        counts[get(it, grid)] += 1
        if i % 50 == 0 or i == len(todo):
            log.info("%d/%d %s", i, len(todo), counts)


if __name__ == "__main__":
    main()
