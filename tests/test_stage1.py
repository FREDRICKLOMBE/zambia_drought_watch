"""Stage 1 tests on small synthetic data (no network needed)."""

import numpy as np
import pandas as pd
import geopandas as gpd
import pytest
import rasterio
import shapely
from affine import Affine
from shapely.geometry import box

from zdw import chirps, cropland
from zdw.aggregate import Aggregator, check
from zdw.boundaries import assign_provinces
from zdw.grid import Grid, coverage_fractions, worldcover_tiles
from zdw.weights import cell_weights, fallback_summary

RES = 0.05


def small_grid():
    # 4 x 4 cells: lon 30.0-30.2, lat -10.2 to -10.0
    return Grid.from_bbox((30.0, -10.2, 30.2, -10.0))


# --- grid ---------------------------------------------------------------------

def test_grid_rejects_unaligned_bbox():
    with pytest.raises(ValueError):
        Grid.from_bbox((30.01, -10.2, 30.2, -10.0))


def test_coverage_full_and_partial():
    g = small_grid()
    # covers the whole first column and half of the second
    geom = box(30.0, -10.2, 30.075, -10.0)
    rows, cols, frac = coverage_fractions(g, geom)
    got = {(r, c): f for r, c, f in zip(rows, cols, frac)}
    for r in range(4):
        assert got[(r, 0)] == pytest.approx(1.0)
        assert got[(r, 1)] == pytest.approx(0.5)
    assert all(c in (0, 1) for (_, c) in got)
    # total covered area equals the polygon area in cell units
    assert frac.sum() == pytest.approx(geom.area / RES**2)


def test_offset_of_detects_misalignment():
    g = small_grid()
    assert g.offset_of(Affine(RES, 0, 29.9, 0, -RES, -9.9)) == (-2, -2)
    with pytest.raises(ValueError):
        g.offset_of(Affine(RES, 0, 29.925, 0, -RES, -9.9))
    with pytest.raises(ValueError):
        g.offset_of(Affine(0.1, 0, 30.0, 0, -0.1, -10.0))


def test_worldcover_tiles_cover_zambia():
    tiles = worldcover_tiles()
    assert len(tiles) == 25
    assert "S12E027" in tiles and "S21E021" in tiles and "S09E033" in tiles


# --- CHIRPS clip --------------------------------------------------------------

def write_raster(path, data, transform, nodata=-9999.0, dtype="float32"):
    with rasterio.open(path, "w", driver="GTiff", height=data.shape[0], width=data.shape[1],
                       count=1, dtype=dtype, crs="EPSG:4326", transform=transform,
                       nodata=nodata) as dst:
        dst.write(data.astype(dtype), 1)


def test_clip_to_grid_takes_the_right_window(tmp_path):
    g = small_grid()
    # a larger "Africa" raster starting 1 degree west and north of the grid
    big = np.arange(40 * 40, dtype="float32").reshape(40, 40)
    t = Affine(RES, 0, 29.0, 0, -RES, -9.0)
    write_raster(tmp_path / "a.tif", big, t)
    with rasterio.open(tmp_path / "a.tif") as src:
        data, profile = chirps.clip_to_grid(src, g)
    assert data.shape == (4, 4)
    np.testing.assert_array_equal(data, big[20:24, 20:24])
    assert profile["transform"] == g.transform


def test_clip_rejects_offset_raster(tmp_path):
    g = small_grid()
    t = Affine(RES, 0, 29.025, 0, -RES, -9.0)  # half a cell off
    write_raster(tmp_path / "b.tif", np.zeros((40, 40)), t)
    with rasterio.open(tmp_path / "b.tif") as src:
        with pytest.raises(ValueError):
            chirps.clip_to_grid(src, g)


def test_items_counts():
    assert len(chirps.items("monthly", "1981-01", "1981-12")) == 12
    assert len(chirps.items("dekad", "1981-01", "1981-02")) == 6
    assert len(chirps.items("daily", "2024-02", "2024-02")) == 29  # leap year
    d = chirps.items("daily", "1981-01", "1981-01")[0]
    assert d.url.endswith("/daily/final/rnl/cogs/1981/chirps-v3.0.rnl.1981.01.01.cog")
    m = chirps.items("monthly", "2023-12", "2023-12")[0]
    assert m.url.endswith("/monthly/africa/tifs/chirps-v3.0.2023.12.tif")


# --- cropland -----------------------------------------------------------------

def test_cropland_fraction_counts_pixels(tmp_path):
    g = small_grid()
    n = 4  # 4 x 4 pixels per cell in this test
    px = RES / n
    tile = np.full((4 * n, 4 * n), 10, dtype="uint8")  # tree cover
    tile[0:n, 0:n] = 40  # cell (0,0): all cropland
    tile[n:2 * n, 0:n // 2] = 40  # cell (1,0): half cropland
    tile[2 * n:3 * n, 0:n] = 0  # cell (2,0): no data
    tile[3 * n, 0] = 40  # cell (3,0): 1 of 16 pixels
    write_raster(tmp_path / "t.tif", tile, Affine(px, 0, 30.0, 0, -px, -10.0), nodata=0, dtype="uint8")
    frac = cropland.build([tmp_path / "t.tif"], g)
    assert frac[0, 0] == pytest.approx(1.0)
    assert frac[1, 0] == pytest.approx(0.5)
    assert np.isnan(frac[2, 0])
    assert frac[3, 0] == pytest.approx(1 / 16)
    assert frac[0, 1] == 0.0


def test_cropland_tile_partly_outside_grid(tmp_path):
    g = small_grid()
    n, px = 2, RES / 2
    tile = np.full((8 * n, 8 * n), 40, dtype="uint8")
    # tile starts 2 cells west and 2 cells north of the grid
    write_raster(tmp_path / "t.tif", tile, Affine(px, 0, 29.9, 0, -px, -9.9), nodata=0, dtype="uint8")
    frac = cropland.build([tmp_path / "t.tif"], g)
    assert np.all(frac == 1.0)


# --- weights, fallback, aggregation --------------------------------------------

def two_districts():
    return gpd.GeoDataFrame(
        {"district_id": ["A", "B"]},
        geometry=[box(30.0, -10.2, 30.1, -10.0), box(30.1, -10.2, 30.2, -10.0)], crs=4326)


def test_fallback_rule():
    g = small_grid()
    crop = np.zeros((4, 4), dtype="float32")
    crop[:, :2] = 0.5  # district A: lots of cropland
    crop[0, 2] = 0.5  # district B: one cell only
    w = cell_weights(two_districts(), g, crop)
    # A: 8 cells of equal cropland -> 8 effective cells
    s = fallback_summary(w).set_index("district_id")
    assert s.loc["A", "n_crop_cells"] == 8
    assert s.loc["A", "n_effective_crop_cells"] == pytest.approx(8.0, rel=1e-3)
    assert s.loc["A", "cropland_fallback"]  # fewer than 10 effective cells
    # with a lower effective-cell limit, only the cell-count rule applies
    s = fallback_summary(w, min_effective=5).set_index("district_id")
    assert not s.loc["A", "cropland_fallback"]
    assert s.loc["B", "n_crop_cells"] == 1
    assert s.loc["B", "cropland_fallback"]  # fewer than 5 crop cells


def test_low_share_spread_over_many_cells_does_not_fall_back():
    # 1.5% cropland spread evenly over 40 cells: sparse but stable
    w = pd.DataFrame({"district_id": ["C"] * 40, "area_weight": 1.0,
                      "crop_fraction": 0.015, "crop_weight": 0.015})
    s = fallback_summary(w).set_index("district_id")
    assert s.loc["C", "cropland_share"] == pytest.approx(0.015)
    assert s.loc["C", "n_effective_crop_cells"] == pytest.approx(40.0)
    assert not s.loc["C", "cropland_fallback"]


def test_concentrated_cropland_falls_back():
    # 30 cells with some cropland, but one cell holds almost all of it
    frac = np.full(30, 0.02)
    frac[0] = 0.9
    w = pd.DataFrame({"district_id": "D", "area_weight": 1.0,
                      "crop_fraction": frac, "crop_weight": frac})
    s = fallback_summary(w).set_index("district_id")
    assert s.loc["D", "n_crop_cells"] == 30
    assert s.loc["D", "n_effective_crop_cells"] < 10
    assert s.loc["D", "cropland_fallback"]


def test_effective_cells():
    from zdw.weights import effective_cells
    assert effective_cells(pd.Series([1.0] * 7)) == pytest.approx(7.0)
    assert effective_cells(pd.Series([1.0, 0.0, 0.0])) == pytest.approx(1.0)
    assert effective_cells(pd.Series([0.0, 0.0])) == 0.0


def test_aggregation_means_and_nodata():
    g = small_grid()
    crop = np.zeros((4, 4), dtype="float32")
    crop[:, 0] = 1.0  # A's cropland is all in column 0
    crop[:, 2:] = 1.0  # B is all cropland, but B falls back (force below)
    w = cell_weights(two_districts(), g, crop)
    s = fallback_summary(w)
    # A has only 4 cropland cells, so the rule would make it fall back; set the
    # flags directly to test both paths.
    s["cropland_fallback"] = s["district_id"].eq("B")
    rain = np.zeros((4, 4), dtype="float32")
    rain[:, 0] = 100.0
    rain[:, 1] = 50.0
    rain[:, 2] = 20.0
    rain[:, 3] = -9999.0  # missing
    out = Aggregator(w, s, g).means(rain).set_index("district_id")
    # A: area mean of 100 and 50 (latitudes are almost equal) ~ 75; cropland mean = 100
    assert out.loc["A", "rain_area_mm"] == pytest.approx(75.0, abs=0.01)
    assert out.loc["A", "rain_crop_mm"] == pytest.approx(100.0)
    assert out.loc["A", "rain_agri_mm"] == pytest.approx(100.0)
    # B: half its cells missing -> mean over the valid half, valid_share ~ 0.5
    assert out.loc["B", "rain_area_mm"] == pytest.approx(20.0)
    assert out.loc["B", "valid_share"] == pytest.approx(0.5, abs=0.001)
    assert out.loc["B", "rain_agri_mm"] == out.loc["B", "rain_area_mm"]


def test_aggregation_all_missing_gives_nan():
    g = small_grid()
    w = cell_weights(two_districts(), g, np.ones((4, 4), dtype="float32"))
    s = fallback_summary(w)
    out = Aggregator(w, s, g).means(np.full((4, 4), -9999.0)).set_index("district_id")
    assert np.isnan(out.loc["A", "rain_area_mm"]) and out.loc["A", "valid_share"] == 0


def test_check_catches_duplicates_and_gaps():
    ok = pd.DataFrame({"district_id": ["A", "B"], "period": ["2024-01"] * 2, "valid_share": 1.0})
    check(ok, 2)
    with pytest.raises(ValueError):
        check(pd.concat([ok, ok.iloc[[0]]]), 2)
    with pytest.raises(ValueError):
        check(ok.iloc[[0]], 2)


# --- boundaries ---------------------------------------------------------------

def q_contains_centroid(geom, p):
    return p.loc[p["shapeName"] == "Q"].geometry.iloc[0].contains(geom.centroid)


def test_province_assignment_handles_concave_district():
    # A C-shaped district whose centroid falls outside it (in province Q's hole area)
    c_shape = shapely.difference(box(0, 0, 3, 3), box(1, 1, 3, 2))
    d = gpd.GeoDataFrame({"shapeID": ["d1"], "shapeName": ["C"]}, geometry=[c_shape], crs=4326)
    p = gpd.GeoDataFrame({"shapeName": ["P", "Q"]},
                         geometry=[shapely.difference(box(-1, -1, 4, 4), box(1, 1, 3, 2)), box(1, 1, 3, 2)],
                         crs=4326)
    assert q_contains_centroid(c_shape, p)
    out = assign_provinces(d, p)
    assert out.loc[0, "province"] == "P"
    assert out.loc[0, "province_overlap"] == pytest.approx(1.0)


def test_clip_real_chirps_africa_header(tmp_path):
    """Regression: CHIRPS v3 Africa files store the cell size in single precision.

    Header read from the CHC server (December 2026): origin 20 W, 40 N,
    cell size 0.05000000074505806, 1500 x 1600 cells. Flooring the window
    offset picked the cell one to the west of Zambia's grid origin.
    """
    g = Grid.from_bbox()  # the real Zambia grid
    a = 0.05000000074505806
    data = np.zeros((1600, 1500), dtype="float32")
    r0, c0 = round((40 - g.north) / 0.05), round((g.west + 20) / 0.05)  # 960, 830
    data[r0, c0] = 7.0  # grid's top-left cell
    data[r0 + g.height - 1, c0 + g.width - 1] = 9.0  # grid's bottom-right cell
    data[r0, c0 - 1] = 99.0  # the cell the old code wrongly started from
    write_raster(tmp_path / "africa.tif", data, Affine(a, 0, -20.0, 0, -a, 40.0))
    with rasterio.open(tmp_path / "africa.tif") as src:
        out, profile = chirps.clip_to_grid(src, g)
    assert out.shape == (g.height, g.width)
    assert out[0, 0] == 7.0 and out[-1, -1] == 9.0
    assert 99.0 not in out
    assert profile["transform"] == g.transform


def test_offset_tolerance_still_catches_real_shifts():
    g = small_grid()
    a = 0.05000000074505806
    # single-precision size over ~1000 cells: accepted
    assert g.offset_of(Affine(a, 0, 30.0 - 1000 * a, 0, -a, -10.0)) == (0, -1000)
    # a shift of a hundredth of a cell (~550 m): rejected
    with pytest.raises(ValueError):
        g.offset_of(Affine(RES, 0, 30.0005, 0, -RES, -10.0))


def test_unfinished_downloads_are_ignored(tmp_path):
    from zdw.aggregate import period_of, rainfall_files
    for name in ["chirps-v3.0.dekad.1981-01-1.tif", "chirps-v3.0.dekad.1981-01-2.tif",
                 "chirps-v3.0.dekad.1981-01-3.part.tif", "notes.tif"]:
        (tmp_path / name).write_bytes(b"")
    files = rainfall_files(tmp_path, "dekad")
    assert [p.name for p in files] == ["chirps-v3.0.dekad.1981-01-1.tif",
                                       "chirps-v3.0.dekad.1981-01-2.tif"]
    with pytest.raises(ValueError):
        period_of(tmp_path / "chirps-v3.0.dekad.1981-01-3.part.tif", "dekad")


def test_pentad_items_and_rainy_season_filter():
    p = chirps.items("pentad", "2023-12", "2023-12")
    assert len(p) == 6
    assert p[0].url.endswith("/pentads/africa/tifs/chirps-v3.0.2023.12.1.tif")
    assert p[-1].period == "2023-12-6" and p[0].product == "pentad"
    # Oct 1981 to Apr 1982: 7 rainy months, May-Sep skipped
    season = chirps.items("pentad", "1981-10", "1982-09", rainy_season_only=True)
    assert len(season) == 7 * 6
    assert {it.period[:7] for it in season} == {
        "1981-10", "1981-11", "1981-12", "1982-01", "1982-02", "1982-03", "1982-04"}
    assert len(chirps.items("pentad", "1981-10", "1982-09")) == 12 * 6


def test_aggregate_knows_pentads():
    from zdw.aggregate import VERSION, period_of
    from pathlib import Path
    assert VERSION["pentad"] == "final"
    assert period_of(Path("chirps-v3.0.pentad.2023-12-6.tif"), "pentad") == "2023-12-6"
