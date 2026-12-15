"""Stage 3c design matrix follows the pre-registered plan (methodology Section 6)."""

import numpy as np
import pandas as pd
import pytest

from zdw import stage3c


def _rows():
    return pd.DataFrame({
        "district_id": ["SW", "N", "SW", "N"],
        "month": [10, 1, 2, 4],
        "clim_prob": [0.2, 0.0, 1.0, 0.25],
        "percentile_rank": [np.nan, 10.0, 60.0, 30.0],
        "below_p20": [np.nan, 1.0, 0.0, 0.0],
        "rain_m1_pct_clim": [np.nan, 50.0, np.inf, 500.0],
        "nino34_anom_3mo": [1.0, -1.0, 2.0, 0.5],
    })


def test_rainfall_design_fills_and_flags_missing_values():
    X = stage3c.design(_rows(), {"SW"}, enso=False)
    assert X.loc[0, "pct_rank_m1"] == 50 and X.loc[0, "pct_rank_missing"] == 1
    assert X.loc[0, "rain_m1_pct_clim"] == 100 and X.loc[0, "rain_m1_pct_missing"] == 1
    assert X.loc[2, "rain_m1_pct_missing"] == 1  # infinite share treated as missing
    assert X.loc[3, "rain_m1_pct_clim"] == 300  # capped
    assert np.isfinite(X["logit_clim"]).all()  # 0 and 1 are clipped
    assert "month_10" not in X and X.loc[1, "month_01"] == 1
    assert X["south_west"].tolist() == [1, 0, 1, 0]
    assert not any(c.startswith("nino") for c in X)


def test_enso_design_adds_three_terms_only():
    A = stage3c.design(_rows(), {"SW"}, enso=False)
    B = stage3c.design(_rows(), {"SW"}, enso=True)
    assert list(B.columns[: len(A.columns)]) == list(A.columns)
    assert list(B.columns[len(A.columns):]) == ["nino34_3mo", "nino34_x_south_west", "nino34_x_dec_mar"]
    assert B["nino34_x_south_west"].tolist() == [1.0, 0.0, 2.0, 0.0]
    assert B["nino34_x_dec_mar"].tolist() == [0.0, -1.0, 2.0, 0.0]


def test_missing_enso_is_an_error():
    r = _rows()
    r.loc[1, "nino34_anom_3mo"] = np.nan
    with pytest.raises(ValueError):
        stage3c.design(r, {"SW"}, enso=True)


def test_enso_seasons_uses_dec_to_feb():
    n = pd.DataFrame([(y, m, 27.0) for y in range(1991, 2026) for m in range(1, 13)],
                     columns=["year", "month", "nino34_c"])
    n.loc[(n["year"] == 2015) & (n["month"] == 12), "nino34_c"] = 30.0
    n.loc[(n["year"] == 2016) & (n["month"].isin([1, 2])), "nino34_c"] = 30.0
    e = stage3c.enso_seasons(n, 2015, 2016)
    assert e.loc[0, "phase"] == "El Niño" and e.loc[1, "phase"] == "neutral"
