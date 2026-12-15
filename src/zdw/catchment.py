"""Upper Zambezi catchment above Lake Kariba (methodology Section 1): water-supply context.

District rainfall misses water stress driven by rain upstream: Lake Kariba's level
depends on the upper Zambezi, much of which lies in Angola, Namibia and Botswana.
This module builds one monthly rainfall series for that catchment, with the same
observed-deficit indicators as the districts (1991-2020 base). It is context only
and never sets a district's alert level.

Catchment: the main-stem HydroBASINS level-6 basin at the Kariba dam wall (the basin
near the wall with the largest upstream area) and every basin upstream of it, traced
with NEXT_DOWN. The area is checked against a plausible range.

Usage (in order):
  python -m zdw.catchment boundary            # HydroBASINS Africa level 6 (18 MB zip), catchment polygon
  python -m zdw.catchment download --start 1990-10 --end 2026-10
                                              # CHIRPS monthly Final, rainy-season months,
                                              # clipped to the catchment's box
  python -m zdw.catchment series              # catchment_monthly.csv with indicators

Outputs: data/processed/catchment_upper_zambezi.geojson, data/processed/catchment_monthly.csv
"""

from __future__ import annotations

import argparse
import logging
import math
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
import shapely

from . import config
from . import indicators as ind
from .grid import Grid, area_factor, coverage_fractions

log = logging.getLogger(__name__)

CATCHMENT_ID = "upper_zambezi_kariba"
CATCHMENT_NAME = "Upper Zambezi above Lake Kariba"
RAW_DIR = config.RAW / "hydrobasins"
CHIRPS_DIR = config.RAW / "chirps_catchment"
POLYGON_OUT = config.PROCESSED / "catchment_upper_zambezi.geojson"
SERIES_OUT = config.PROCESSED / "catchment_monthly.csv"


# --- catchment polygon ----------------------------------------------------------------

def upstream_ids(next_down: dict[int, int], outlet: int) -> set[int]:
    """The outlet basin and every basin whose NEXT_DOWN chain reaches it."""
    children = defaultdict(list)
    for b, d in next_down.items():
        children[d].append(b)
    out, todo = {outlet}, [outlet]
    while todo:
        for c in children.get(todo.pop(), []):
            if c not in out:
                out.add(c)
                todo.append(c)
    return out


def outlet_basin(basins, dam=config.KARIBA_DAM, search=config.KARIBA_SEARCH_DEG) -> int:
    """The main-stem basin at the dam: largest upstream area among basins near the wall."""
    near = basins[basins.intersects(shapely.Point(dam).buffer(search))]
    if near.empty:
        raise ValueError(f"no basin within {search} degrees of the Kariba dam {dam}")
    return int(near.loc[near["UP_AREA"].idxmax(), "HYBAS_ID"])


def catchment(basins, dam=config.KARIBA_DAM):
    """Dissolved catchment polygon, the basin ids in it and the outlet. basins: a
    GeoDataFrame with HYBAS_ID, NEXT_DOWN and UP_AREA, in lon/lat."""
    outlet = outlet_basin(basins, dam)
    ids = upstream_ids(dict(zip(basins["HYBAS_ID"].astype(int), basins["NEXT_DOWN"].astype(int))),
                       outlet)
    sel = basins[basins["HYBAS_ID"].astype(int).isin(ids)]
    return shapely.union_all(sel.geometry.to_numpy()), sorted(ids), outlet


def grid_for(geom, res: float = config.GRID_RES, pad: float = 0.1) -> Grid:
    """The CHIRPS-aligned grid covering geom's box, padded and snapped outwards."""
    w, s, e, n = geom.bounds
    snap = lambda v, f: round(f((v) / res) * res, 6)  # noqa: E731
    return Grid.from_bbox((snap(w - pad, math.floor), snap(s - pad, math.floor),
                           snap(e + pad, math.ceil), snap(n + pad, math.ceil)), res)


def boundary() -> None:
    import geopandas as gpd

    from .manifest import fetch, record
    dest = RAW_DIR / Path(config.HYDROBASINS_AFRICA_URL).name
    if not dest.exists():
        log.info("downloading HydroBASINS Africa, level %d (18 MB): %s", config.HYDROBASINS_LEVEL,
                 config.HYDROBASINS_AFRICA_URL)
        fetch(config.HYDROBASINS_AFRICA_URL, dest)
        record("HydroBASINS Africa v1c (standard)", config.HYDROBASINS_AFRICA_URL, dest,
               "HydroSHEDS licence; level 6 used")
    with zipfile.ZipFile(dest) as z:
        shp = next(n for n in z.namelist() if n.endswith(f"lev{config.HYDROBASINS_LEVEL:02d}_v1c.shp"))
    basins = gpd.read_file(f"zip://{dest}!{shp}").to_crs("EPSG:4326")
    geom, ids, outlet = catchment(basins)
    area_km2 = float(gpd.GeoSeries([geom], crs="EPSG:4326").to_crs("ESRI:102022").area.iat[0] / 1e6)
    lo, hi = config.CATCHMENT_AREA_RANGE_KM2
    if not lo <= area_km2 <= hi:
        raise SystemExit(f"catchment area {area_km2:,.0f} km2 is outside {lo:,}-{hi:,} km2: "
                         "check the outlet basin before using the series")
    out = gpd.GeoDataFrame({"catchment_id": [CATCHMENT_ID], "name": [CATCHMENT_NAME],
                            "outlet_hybas_id": [outlet], "n_basins": [len(ids)],
                            "area_km2": [round(area_km2)]}, geometry=[geom], crs="EPSG:4326")
    POLYGON_OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_file(POLYGON_OUT, driver="GeoJSON")
    g = grid_for(geom)
    log.info("catchment: %d level-%d basins, %.0f km2, box %s; wrote %s", len(ids),
             config.HYDROBASINS_LEVEL, area_km2, g.bounds, POLYGON_OUT)


def load_polygon():
    import geopandas as gpd
    if not POLYGON_OUT.exists():
        raise SystemExit("no catchment polygon: run `python -m zdw.catchment boundary` first")
    return gpd.read_file(POLYGON_OUT).geometry.iat[0]


# --- rainfall -------------------------------------------------------------------------

def download(start: str, end: str) -> None:
    from . import chirps
    g = grid_for(load_polygon())
    todo = chirps.items("monthly", start, end, rainy_season_only=True)
    counts = {"ok": 0, "skip": 0, "missing": 0}
    for i, it in enumerate(todo, 1):
        counts[chirps.get(it, g, CHIRPS_DIR)] += 1
        if i % 25 == 0 or i == len(todo):
            log.info("%d/%d %s", i, len(todo), counts)


def cell_weights(grid: Grid, geom) -> tuple[np.ndarray, np.ndarray]:
    """Flat cell indices and area weights (coverage x cos latitude) of the catchment."""
    rows, cols, frac = coverage_fractions(grid, geom)
    w = frac * area_factor(grid.cell_center_lat(rows))
    return rows * grid.width + cols, w


def mean_rain(data: np.ndarray, flat: np.ndarray, w: np.ndarray,
              nodata: float = config.CHIRPS_NODATA) -> tuple[float, float]:
    """Area-weighted mean over valid cells, and the share of the weight with data."""
    v = data.ravel()[flat].astype(float)
    ok = np.isfinite(v) & (v != nodata) & (v >= 0)
    if not ok.any():
        return float("nan"), 0.0
    return float(np.sum(w[ok] * v[ok]) / np.sum(w[ok])), float(np.sum(w[ok]) / np.sum(w))


def monthly_series(files: list[Path], grid: Grid, geom) -> pd.DataFrame:
    flat, w = cell_weights(grid, geom)
    rows = []
    for p in sorted(files):
        with rasterio.open(p) as src:
            if grid.offset_of(src.transform) != (0, 0) or src.shape != (grid.height, grid.width):
                raise ValueError(f"{p.name} is not on the catchment grid")
            mm, share = mean_rain(src.read(1), flat, w)
        period = p.name.removesuffix(".tif").split(".monthly.")[1]
        rows.append({"district_id": CATCHMENT_ID, "period": period, "rain_area_mm": mm,
                     "valid_share": share})
    return pd.DataFrame(rows)


SERIES_COLS = ["catchment_id", "period", "season_label", "month", "window", "monthly_mm",
               "obs_total_mm", "p20_mm", "p10_mm", "n_base", "percentile_rank", "spi3", "below_p20",
               "below_p10", "deficit_duration_months", "valid_share", "data_version", "base_period"]


def indicators_for(monthly: pd.DataFrame) -> pd.DataFrame:
    """The Section 3 observed-deficit indicators for the catchment series (1991-2020 base)."""
    mi, _ = ind.monthly_indicators(monthly, ind.BASE, value="rain_area_mm")
    mi["season_label"] = mi["season"].map(ind.season_label)
    mi["base_period"] = ind.as_base(ind.BASE).label
    mi["data_version"] = "final"
    mi = mi.merge(monthly[["period", "valid_share"]], on="period", how="left")
    return mi.rename(columns={"district_id": "catchment_id"})[SERIES_COLS]


def series() -> None:
    geom = load_polygon()
    g = grid_for(geom)
    files = sorted(p for p in (CHIRPS_DIR / "monthly").glob("chirps-v3.0.monthly.*.tif")
                   if not p.name.endswith(".part.tif"))
    if not files:
        raise SystemExit("no catchment rainfall files: run `python -m zdw.catchment download` first")
    m = monthly_series(files, g, geom)
    low = m[m["valid_share"] < 0.95]
    if len(low):
        log.warning("%d months have rainfall data for < 95%% of the catchment", len(low))
    out = indicators_for(m)
    out.to_csv(SERIES_OUT, index=False, float_format="%.4f")
    log.info("wrote %s: %d rainy-season months, %s to %s", SERIES_OUT, len(out),
             out["period"].min(), out["period"].max())


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("boundary")
    d = sub.add_parser("download")
    d.add_argument("--start", default="1990-10")
    d.add_argument("--end", required=True, help="last month of Final data, YYYY-MM")
    sub.add_parser("series")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if a.cmd == "boundary":
        boundary()
    elif a.cmd == "download":
        download(a.start, a.end)
    else:
        series()


if __name__ == "__main__":
    main()
