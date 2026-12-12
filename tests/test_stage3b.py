"""Stage 3b tests: the Niño 3.4 extension and model variants."""

import numpy as np
import pandas as pd
import pytest

from zdw import backtest as bt
from zdw import enso
from zdw import evaluate as ev

from test_stage3 import synthetic

SAMPLE = """ YR   MON  TOTAL ClimAdjust ANOM
1949  12   25.09   26.24   -1.15
1950   1   24.86   26.18   -1.33
1950   2   25.11   26.57   -1.46
"""


def test_parse_cpc_file():
    df = enso.parse(SAMPLE)
    assert list(df.columns) == ["year", "month", "nino34_c"]
    assert len(df) == 3 and df.iloc[0].tolist() == [1949, 12, 25.09]
    with pytest.raises(ValueError):
        enso.parse("<html>Not Found</html>")


def nino_series(first=1950, last=2003, seed=0):
    rng = np.random.default_rng(seed)
    rows = [(y, m, 27 + np.sin(m / 12 * 2 * np.pi) + rng.normal(0, 0.8))
            for y in range(first, last + 1) for m in range(1, 13)]
    return pd.DataFrame(rows, columns=["year", "month", "nino34_c"])


def test_enso_climatology_uses_earlier_seasons_only():
    n = nino_series()
    a = bt.enso_anomalies(n, 2001)
    n2 = n.copy()
    sel = (n2["year"] == 2001) & (n2["month"] == 12)  # season 2001 (the test season)
    n2.loc[sel, "nino34_c"] += 5
    b = bt.enso_anomalies(n2, 2001)
    # only that month's own anomaly changes; the December climatology does not
    diff = (a - b).abs()
    assert diff.loc[(2001, 12)] == pytest.approx(5)
    assert diff.drop(index=(2001, 12)).max() == pytest.approx(0)


def test_enso_features_never_use_month_t_minus_1():
    """T-1's value may not be published by the 3rd of T, so it must not matter."""
    n = nino_series()
    t = pd.DataFrame({"district_id": "A", "year": [2002], "month": [2]})  # target Feb 2002
    a = bt.add_extensions(t, None, bt.enso_anomalies(n, 2001))
    n2 = n.copy()
    n2.loc[(n2["year"] == 2002) & (n2["month"] == 1), "nino34_c"] += 5  # January = T-1
    b = bt.add_extensions(t, None, bt.enso_anomalies(n2, 2001))
    for f in bt.ENSO_FEATURES:
        assert a[f].iloc[0] == pytest.approx(b[f].iloc[0])
    # December (T-2) does matter
    n3 = n.copy()
    n3.loc[(n3["year"] == 2001) & (n3["month"] == 12), "nino34_c"] += 5
    c = bt.add_extensions(t, None, bt.enso_anomalies(n3, 2001))
    assert c["nino34_anom_lag2"].iloc[0] == pytest.approx(a["nino34_anom_lag2"].iloc[0] + 5)


def test_district_locations_are_area_weighted_centres():
    w = pd.DataFrame({"district_id": ["A", "A"], "row": [0, 0], "col": [0, 2],
                      "area_weight": [1.0, 3.0]})
    loc = bt.district_locations(w)
    from zdw.grid import Grid
    g = Grid.from_bbox()
    assert loc.loc["A", "district_lat"] == pytest.approx(g.north - 0.5 * g.res)
    assert loc.loc["A", "district_lon"] == pytest.approx(g.west + (0.25 * 0.5 + 0.75 * 2.5) * g.res)


def test_variants_share_folds_and_core_is_unchanged():
    m, d, p = synthetic()
    n = nino_series()
    loc = pd.DataFrame({"district_lat": [-10.0, -13.0, -16.0], "district_lon": [28.0, 30.0, 25.0]},
                       index=pd.Index(["D0", "D1", "D2"], name="district_id"))
    tests, infos = bt.run_fold_variants(2001, m, d, p, None, ("rainfall", "location", "enso"), loc, n)
    assert set(tests) == {"rainfall", "location", "enso"}
    core, _ = bt.run_fold(2001, m, d, p)
    np.testing.assert_allclose(tests["rainfall"].sort_values(["district_id", "month"])["prob_model"],
                               core.sort_values(["district_id", "month"])["prob_model"])
    for v in tests:
        assert len(tests[v]) == 21 and infos[v]["variant"] == v
    assert tests["enso"]["nino34_anom_lag2"].notna().all()


def test_paired_difference_of_a_model_with_itself_is_zero():
    rng = np.random.default_rng(2)
    n = 300
    a = pd.DataFrame({"district_id": "A", "year": np.repeat(range(2001, 2011), 30),
                      "month": np.tile(range(1, 31), 10), "season": np.repeat(range(10), 30),
                      "label": (rng.random(n) < 0.2).astype(float), "prob_model": rng.random(n),
                      "prob_climatology": 0.2})
    a["flag_model"] = a["prob_model"] > 0.5
    d = ev.paired_difference(a, a.copy())
    assert d["bss_difference"] == pytest.approx(0) and d["f1_difference"] == pytest.approx(0)
    assert d["bss_difference_ci"][0] == pytest.approx(0) and d["bss_difference_ci"][1] == pytest.approx(0)
