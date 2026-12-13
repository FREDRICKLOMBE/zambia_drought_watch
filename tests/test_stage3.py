"""Stage 3 tests: backtest rules, leakage, evaluation and the replay."""

from datetime import date

import numpy as np
import pandas as pd
import pytest

from zdw import backtest as bt
from zdw import config
from zdw import evaluate as ev
from zdw import indicators as ind


def synthetic(n_districts=3, first=1980, last=2002, seed=7):
    """Monthly, dekadal and pentadal tables for a few districts, consistent with each other."""
    rng = np.random.default_rng(seed)
    m_rows, d_rows, p_rows = [], [], []
    for d in range(n_districts):
        did = f"D{d}"
        for y in range(first, last + 1):
            for m in range(1, 13):
                rainy = m in (10, 11, 12, 1, 2, 3, 4)
                pent = rng.gamma(2.0, 8.0, 6) if rainy else np.zeros(6)
                for k in range(6):
                    p_rows.append((did, f"{y}-{m:02d}-{k + 1}", float(pent[k])))
                for k in range(3):
                    d_rows.append((did, f"{y}-{m:02d}-{k + 1}", float(pent[2 * k] + pent[2 * k + 1])))
                m_rows.append((did, f"{y}-{m:02d}", float(pent.sum())))
    cols = ["district_id", "period", "rain_agri_mm"]
    rainy_p = [r for r in p_rows if int(r[1][5:7]) in (10, 11, 12, 1, 2, 3, 4)]
    return (pd.DataFrame(m_rows, columns=cols), pd.DataFrame(d_rows, columns=cols),
            pd.DataFrame(rainy_p, columns=cols))


def test_season_base_excludes_the_test_season():
    b = ind.Base(1981, 2000, by="season")
    # Oct-Dec 2000 belong to season 2000 (training); Oct 2001 to season 2001 (test)
    assert b.months([2000, 2001, 2001], [10, 4, 10]).tolist() == [True, True, False]
    # a calendar-year base would wrongly include October 2001 when last year is 2001
    assert ind.Base(1981, 2001).months([2001], [10]).tolist() == [True]
    assert b.seasons([1980, 1981, 2000, 2001]).tolist() == [False, True, True, False]


def test_single_month_thresholds_use_base_only():
    m, _, _ = synthetic()
    wide = bt.month_table(m)
    thr = bt.single_month_thresholds(wide, ind.Base(1981, 1990, by="season"))
    v = m[(m["district_id"] == "D0") & m["period"].str.endswith("-01")]
    v = v[v["period"].str[:4].astype(int).between(1982, 1991)]["rain_agri_mm"]  # Jan of seasons 1981-1990
    assert thr.loc[("D0", 1), "p20_mm"] == pytest.approx(np.percentile(v, 20))
    assert thr.loc[("D0", 1), "n_base"] == 10


def test_choose_cutoff_maximises_f1():
    y = np.array([1, 1, 0, 0, 0, 1, 0, 0])
    p = np.array([0.9, 0.8, 0.7, 0.2, 0.1, 0.6, 0.3, 0.05])
    cut, f1 = bt.choose_cutoff(y, p)
    # events at 0.9, 0.8, 0.6 and a non-event at 0.7: best is to flag all >= 0.6
    # (tp 3, fp 1, fn 0) -> F1 = 6/7; ties between 0.31 and 0.60 go to the highest
    assert f1 == pytest.approx(6 / 7)
    assert cut == pytest.approx(0.6)


def test_fold_has_no_leakage_from_future_months():
    """Changing the test season's April rainfall (never known on any alert date
    in that season) must not change any prediction or threshold of that season."""
    m, d, p = synthetic()
    S = 2001
    a, _ = bt.run_fold(S, m, d, p)
    m2, d2, p2 = m.copy(), d.copy(), p.copy()
    for t in (m2, d2, p2):
        sel = t["period"].astype(str).str.startswith("2002-04")
        t.loc[sel, "rain_agri_mm"] = t.loc[sel, "rain_agri_mm"] * 0 + 999.0
    b, _ = bt.run_fold(S, m2, d2, p2)
    a, b = a.sort_values(["district_id", "month"]), b.sort_values(["district_id", "month"])
    np.testing.assert_allclose(a["prob_model"], b["prob_model"])
    np.testing.assert_allclose(a["p20_target_mm"], b["p20_target_mm"])
    assert (a["flag_persistence"].to_numpy() == b["flag_persistence"].to_numpy()).all()
    # only the April label may change
    diff = a["label"].to_numpy() != b["label"].to_numpy()
    assert set(a.loc[diff, "month"]) <= {4}


def test_fold_rows_and_baselines():
    m, d, p = synthetic()
    test, info = bt.run_fold(2001, m, d, p)
    assert len(test) == 3 * 7  # 3 districts x Oct-Apr
    assert (test["season"] == 2001).all()
    assert info["n_train"] > 0 and 0 < info["cutoff"] < 1
    # persistence never flags October (September is outside the rainy season)
    assert not test.loc[test["month"] == 10, "flag_persistence"].any()
    assert test["prob_climatology"].between(0.1, 0.3).all()
    assert (test["issue_date"] == [date(y, mo, 3) for y, mo in zip(test["year"], test["month"])]).all()


def test_bootstrap_sums_match_direct_metrics():
    rng = np.random.default_rng(1)
    n = 400
    df = pd.DataFrame({
        "season": np.repeat([f"s{i}" for i in range(8)], n // 8),
        "label": rng.random(n) < 0.2,
        "prob_model": rng.random(n), "prob_climatology": 0.2,
    })
    df["flag_model"] = df["prob_model"] > 0.6
    df["flag_persistence"] = rng.random(n) < 0.2
    st = ev.season_stats(df)
    res = ev.from_sums(st.sum().to_numpy(), list(st.columns))
    m = ev.metrics(df.assign(label=df["label"].astype(float)), "x")
    assert res["f1_model"] == pytest.approx(m["model_f1"])
    assert res["f1_persistence"] == pytest.approx(m["persistence_f1"])
    assert res["bss"] == pytest.approx(m["bss"])
    assert m["f1_model_ci_low"] <= m["model_f1"] <= m["f1_model_ci_high"]
    rate = df["label"].mean()
    assert m["always_flag_f1"] == pytest.approx(2 * rate / (1 + rate))


def test_replay_levels_follow_section_7():
    preds = pd.DataFrame({
        "fold": 2023, "district_id": ["A", "A", "A", "B"], "season": "2023-24",
        "year": [2023, 2024, 2024, 2024], "month": [12, 1, 2, 2],
        "issue_date": [date(2023, 12, 3), date(2024, 1, 3), date(2024, 2, 3), date(2024, 2, 3)],
        "data_version": "final", "prob_model": [0.1, 0.5, 0.6, 0.1], "flag_model": [False, True, True, False],
        "cutoff": 0.4, "target_mm": 1.0, "p20_target_mm": 2.0, "label": 1.0,
    })
    op = pd.DataFrame({
        "district_id": ["A", "A", "A", "B"], "year": [2023, 2023, 2024, 2024], "month": [11, 12, 1, 1],
        "window": "3-month", "obs_total_mm": 1.0, "p20_mm": 2.0, "p10_mm": 1.5,
        "below_p20": [True, False, True, False], "below_p10": [False, False, True, False],
        "deficit_duration_months": [1, 0, 1, 0], "dry_spell_decfeb_days": [np.nan, 5, 25, 0],
        "onset_status": "confirmed",
    })
    nino = pd.DataFrame({"year": [1991] * 12 + [2023] * 12, "month": list(range(1, 13)) * 2,
                         "nino34_c": [27.0] * 12 + [27.0] * 9 + [28.0, 28.5, 28.0]})
    r, lead = ev.replay(preds, op, nino=nino)
    lv = dict(zip(zip(r["district_id"], r["month"]), r["level"]))
    assert lv[("A", 12)] == "Watch"  # November below P20 only
    assert lv[("A", 1)] == "None"  # model flag only: the model no longer sets a level
    assert lv[("A", 2)] == "Alert"  # P10 and a 25-day dry spell: two Warning conditions
    assert lv[("B", 2)] == "None"
    a = lead.set_index("district_id").loc["A"]
    assert a["first_watch"] == date(2023, 12, 3)
    assert a["first_warning"] == date(2024, 2, 3)
    assert a["first_alert"] == date(2024, 2, 3)
    assert a["alert_weeks_before_declaration"] == pytest.approx(round((date(2024, 2, 29) - date(2024, 2, 3)).days / 7, 1))
    assert "model" not in " ".join(r["triggers"])
    # ENSO context: month T-2 against the 1991-2020 base (27.0 for every month here)
    enso = dict(zip(zip(r["district_id"], r["month"]), zip(r["nino34_anom_c"], r["enso_phase"])))
    assert enso[("A", 12)] == (1.0, "El Niño")  # October 2023: 28.0
    assert enso[("A", 1)] == (1.5, "El Niño")  # November 2023
    assert enso[("A", 2)] == (1.0, "El Niño")  # December 2023
    assert ev.enso_context(None, pd.Series([2024]), pd.Series([2])).isna().all().all()


def test_single_warning_condition_is_warning_not_alert():
    preds = pd.DataFrame({
        "fold": 2023, "district_id": ["C"], "season": "2023-24", "year": [2024], "month": [2],
        "issue_date": [date(2024, 2, 3)], "data_version": "final", "prob_model": [0.9],
        "flag_model": [True], "cutoff": 0.4, "target_mm": 1.0, "p20_target_mm": 2.0, "label": 1.0,
    })
    op = pd.DataFrame({
        "district_id": ["C"], "year": [2024], "month": [1], "window": "3-month", "obs_total_mm": 3.0,
        "p20_mm": 2.0, "p10_mm": 1.5, "below_p20": [False], "below_p10": [False],
        "deficit_duration_months": [0], "dry_spell_decfeb_days": [25], "onset_status": "confirmed",
    })
    r, lead = ev.replay(preds, op)
    assert r["level"].iloc[0] == "Warning"  # dry spell alone; the model flag adds nothing
    assert lead["first_watch"].iloc[0] == date(2024, 2, 3)  # levels are nested


def test_preliminary_pentads_replace_month_t_minus_1():
    """Preliminary pentads identical to Final ones change nothing but the label."""
    m, d, p = synthetic()
    # Preliminary archive for Sep 2001 - Mar 2002 (T-1 of every 2001-02 target)
    months = [f"2001-{x:02d}" for x in (9, 10, 11, 12)] + [f"2002-{x:02d}" for x in (1, 2, 3)]
    full_p = []
    # rebuild pentads for every month, including September, from the dekads
    for did in m["district_id"].unique():
        for mo in months:
            pp = p[(p["district_id"] == did) & p["period"].str.startswith(mo)]
            if len(pp) == 0:  # September: not in the rainy-season pentad table; all zero here
                pp = pd.DataFrame({"district_id": did, "period": [f"{mo}-{k}" for k in range(1, 7)],
                                   "rain_agri_mm": 0.0})
            full_p.append(pp)
    prelim = pd.concat(full_p, ignore_index=True)
    a, _ = bt.run_fold(2001, m, d, p)
    b, info = bt.run_fold(2001, m, d, p, prelim=prelim)
    a, b = a.sort_values(["district_id", "month"]), b.sort_values(["district_id", "month"])
    assert (b["data_version"] == "preliminary").all()
    assert info["data_version"] == "preliminary"
    np.testing.assert_allclose(a["prob_model"], b["prob_model"])
    assert (a["flag_persistence"].to_numpy() == b["flag_persistence"].to_numpy()).all()
