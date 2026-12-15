"""Upper Zambezi catchment series (zdw.catchment), on synthetic basins and rasters."""

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
import shapely

from zdw import catchment as cm
from zdw import config
from zdw.grid import Grid


def _basins():
    # A chain 1 -> 2 -> 3 (outlet at the dam) plus 4 -> 2, and 5 draining elsewhere.
    sq = lambda x, y: shapely.box(x, y, x + 1, y + 1)  # noqa: E731
    return gpd.GeoDataFrame({
        "HYBAS_ID": [1, 2, 3, 4, 5],
        "NEXT_DOWN": [2, 3, 0, 2, 0],
        "UP_AREA": [10.0, 30.0, 40.0, 10.0, 5.0],
    }, geometry=[sq(0, 0), sq(1, 0), sq(2, 0), sq(1, 1), sq(2, 1)], crs="EPSG:4326")


def test_upstream_ids_follow_next_down():
    nd = {1: 2, 2: 3, 3: 0, 4: 2, 5: 0}
    assert cm.upstream_ids(nd, 3) == {1, 2, 3, 4}
    assert cm.upstream_ids(nd, 2) == {1, 2, 4}
    assert cm.upstream_ids(nd, 5) == {5}


def test_outlet_is_the_main_stem_basin_near_the_dam():
    # The dam sits on the edge between basins 3 and 5: 3 has the larger upstream area.
    b = _basins()
    assert cm.outlet_basin(b, dam=(2.5, 1.0), search=0.2) == 3
    geom, ids, outlet = cm.catchment(b, dam=(2.5, 1.0))
    assert outlet == 3 and ids == [1, 2, 3, 4]
    assert geom.area == pytest.approx(4.0)


def test_grid_is_snapped_and_contains_the_catchment():
    geom = shapely.box(21.03, -17.98, 28.91, -11.12)
    g = cm.grid_for(geom)
    w, s, e, n = g.bounds
    assert w <= 21.03 - 0.1 + 1e-9 and e >= 28.91 + 0.1 - 1e-9
    assert all(abs(v / config.GRID_RES - round(v / config.GRID_RES)) < 1e-9 for v in (w, s, e, n))


def test_mean_rain_weights_cells_and_skips_nodata():
    g = Grid.from_bbox((0.0, -0.1, 0.1, 0.0))  # 2 x 2 cells
    geom = shapely.box(0.0, -0.1, 0.1, 0.0)
    flat, w = cm.cell_weights(g, geom)
    data = np.array([[10.0, 20.0], [30.0, config.CHIRPS_NODATA]], dtype="float32")
    mm, share = cm.mean_rain(data, flat, w)
    assert mm == pytest.approx(20.0, rel=1e-3)
    assert share == pytest.approx(0.75, rel=1e-3)


def test_indicators_for_the_series_use_the_1991_2020_base():
    rng = np.random.default_rng(1)
    months = [p for p in pd.period_range("1990-10", "2024-04", freq="M").astype(str)
              if int(p[5:]) in config.RAINY_MONTHS]
    m = pd.DataFrame({"district_id": cm.CATCHMENT_ID, "period": months,
                      "rain_area_mm": rng.gamma(2.0, 40.0, len(months)), "valid_share": 1.0})
    out = cm.indicators_for(m)
    assert list(out.columns) == cm.SERIES_COLS
    jan = out[out["month"] == 1]
    assert (jan["n_base"] == 30).all()  # Nov-Jan windows ending 1991-2020
    assert out["percentile_rank"].between(0, 100).all()
    assert set(out["window"]) == {"3-month", "season-to-date"}
