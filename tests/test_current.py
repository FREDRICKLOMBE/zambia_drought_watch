"""Final and Preliminary rainfall combined for current-season monitoring (zdw.current)."""

import numpy as np
import pandas as pd

from zdw import current


def _rows(periods, value=10.0, version="final", district="D1"):
    return pd.DataFrame({
        "district_id": district, "period": periods, "product": "x", "version": version,
        "rain_area_mm": value, "rain_crop_mm": value, "rain_agri_mm": value,
        "cropland_fallback": False, "valid_share": 1.0,
        "district_name": "One", "province": "P"})


def _prelim(year, month, pentads, value=4.0):
    return _rows([f"{year}-{month:02d}-{k}" for k in pentads], value, "prelim-pentad")


def test_dekads_and_months_are_summed_only_when_complete():
    pp = pd.concat([_prelim(2026, 11, range(1, 7)), _prelim(2026, 12, [1, 2, 3])])
    pentads, dekads, months = current.from_prelim_pentads(pp)
    assert set(pentads["version"]) == {"preliminary"}
    # November: three dekads and the month; December: dekad 1 only (pentad 4 missing)
    assert dekads["period"].tolist() == ["2026-11-1", "2026-11-2", "2026-11-3", "2026-12-1"]
    assert np.allclose(dekads["rain_agri_mm"], 8.0)
    assert months["period"].tolist() == ["2026-11"]
    assert months["rain_agri_mm"].iat[0] == 24.0
    assert set(months["version"]) == {"preliminary"}


def test_missing_value_in_a_pentad_blocks_the_sum():
    pp = _prelim(2026, 11, range(1, 7))
    pp.loc[2, "rain_agri_mm"] = np.nan
    _, dekads, months = current.from_prelim_pentads(pp)
    assert "2026-11-2" not in dekads["period"].tolist()
    assert months.empty


def test_final_rows_take_precedence():
    final = _rows(["2026-10", "2026-11"], 50.0)
    prelim = _rows(["2026-11", "2026-12"], 5.0, "preliminary")
    out = current.combine(final, prelim)
    assert out["period"].tolist() == ["2026-10", "2026-11", "2026-12"]
    assert out.set_index("period").loc["2026-11", "version"] == "final"
    assert out.set_index("period").loc["2026-11", "rain_agri_mm"] == 50.0
    assert out.set_index("period").loc["2026-12", "version"] == "preliminary"


def test_load_without_prelim_file_returns_final(tmp_path):
    for name in ("monthly", "dekad", "pentad"):
        _rows(["2026-10"] if name == "monthly" else ["2026-10-1"]).to_csv(
            tmp_path / f"district_{name}.csv", index=False)
    m, d, p = current.load(tmp_path)
    assert len(m) == len(d) == len(p) == 1
    _prelim(2026, 11, range(1, 7)).to_csv(tmp_path / current.PRELIM_FILE, index=False)
    m, d, p = current.load(tmp_path)
    assert m["period"].tolist() == ["2026-10", "2026-11"]
    assert len(d) == 4 and len(p) == 7


def test_monthly_versions_follow_the_window_and_subperiods():
    monthly = pd.concat([_rows([f"2026-{m:02d}" for m in (9, 10)]),
                         _rows(["2026-11"], version="preliminary")])
    dekads = _rows(["2026-10-1"])
    pentads = pd.concat([_rows(["2026-10-1"]), _rows(["2026-11-1"], version="preliminary")])
    mi = pd.DataFrame({"district_id": "D1", "year": [2026, 2026], "month": [10, 11],
                       "window": "season-to-date", "season": 2026})
    v = current.monthly_versions(mi, monthly, dekads, pentads)
    assert v.tolist() == ["final", "preliminary"]
    # a Preliminary pentad alone makes the month preliminary (dry spells use it)
    monthly2 = monthly.assign(version="final")
    assert current.monthly_versions(mi, monthly2, dekads, pentads).tolist() == ["final", "preliminary"]
    # three-month window: a Preliminary month two months back counts
    mi3 = pd.DataFrame({"district_id": "D1", "year": [2027], "month": [1],
                        "window": "3-month", "season": 2026})
    m3 = pd.concat([monthly, _rows(["2026-12", "2027-01"])])
    assert current.monthly_versions(mi3, m3, dekads, pentads.iloc[:1]).tolist() == ["preliminary"]
