"""Stage 2 tests: each indicator rule in methodology Section 3, on synthetic data."""

from datetime import date

import numpy as np
import pandas as pd
import pytest

from zdw import indicators as ind


def monthly_frame(values: dict, did="A") -> pd.DataFrame:
    """values: {'YYYY-MM': mm}."""
    return pd.DataFrame({"district_id": did, "period": list(values),
                         "rain_agri_mm": list(values.values())})


def months(start, end):
    return [f"{p.year}-{p.month:02d}" for p in pd.period_range(start, end, freq="M")]


# --- observed totals ------------------------------------------------------------

def test_observed_total_windows():
    vals = {m: float(i + 1) for i, m in enumerate(months("2000-08", "2001-04"))}
    # Aug=1 Sep=2 Oct=3 Nov=4 Dec=5 Jan=6 Feb=7 Mar=8 Apr=9
    obs = ind.observed_totals(monthly_frame(vals)).set_index("period")
    assert obs.loc["2000-10", "obs_total_mm"] == 3  # season-to-date: Oct only
    assert obs.loc["2000-11", "obs_total_mm"] == 3 + 4  # Oct + Nov, not Sep-Nov
    assert obs.loc["2000-12", "obs_total_mm"] == 3 + 4 + 5  # Oct-Dec
    assert obs.loc["2001-01", "obs_total_mm"] == 4 + 5 + 6  # Nov-Jan
    assert obs.loc["2001-04", "obs_total_mm"] == 7 + 8 + 9
    assert obs.loc["2000-11", "window"] == "season-to-date"
    assert obs.loc["2001-02", "window"] == "3-month"
    assert set(obs["month"]) <= {10, 11, 12, 1, 2, 3, 4}  # no dry-season rows
    assert (obs["season"] == 2000).all()


def test_observed_total_missing_month_gives_nan():
    vals = {m: 10.0 for m in months("2000-10", "2001-03")}
    del vals["2000-12"]
    obs = ind.observed_totals(monthly_frame(vals)).set_index("period")
    assert np.isnan(obs.loc["2001-01", "obs_total_mm"])  # needs December
    assert obs.loc["2001-03", "obs_total_mm"] == 30


# --- percentiles, SPI, deficit duration ---------------------------------------------

def test_percentile_rank_counts_ties_as_half():
    base = np.sort(np.array([10.0, 20.0, 20.0, 30.0]))
    r = ind.percentile_rank(base, np.array([5.0, 20.0, 35.0, np.nan]))
    assert r[0] == 0 and r[1] == pytest.approx(50.0) and r[2] == 100
    assert np.isnan(r[3])


def climate_frame(n_years=30, start=1991, seed=1):
    """Synthetic district: random rainy-season months for n_years seasons."""
    rng = np.random.default_rng(seed)
    vals = {}
    for y in range(start - 1, start + n_years):
        for m in range(1, 13):
            vals[f"{y}-{m:02d}"] = float(rng.gamma(4, 40)) if m in (10, 11, 12, 1, 2, 3, 4) else 0.0
    return monthly_frame(vals)


def test_thresholds_use_base_years_only_and_match_linear_percentile():
    df = climate_frame()
    out, _ = ind.monthly_indicators(df, base_years=(1991, 2000))
    jan = out[out["month"] == 1]
    base = jan[(jan["year"] >= 1991) & (jan["year"] <= 2000)]["obs_total_mm"]
    assert jan["p20_mm"].iloc[0] == pytest.approx(np.percentile(base, 20))
    assert (jan["n_base"] == 10).all()
    # below_p20 is strict
    assert ((jan["obs_total_mm"] < jan["p20_mm"]) == jan["below_p20"]).all()
    # roughly 20% of base years are below their own 20th percentile
    assert base.lt(jan["p20_mm"].iloc[0]).sum() == 2


def test_spi_is_near_zero_at_the_median_and_skipped_with_many_zeros():
    rng = np.random.default_rng(0)
    base = rng.gamma(4, 50, 30)
    v, reason = ind.spi(base, np.array([np.median(base), base.min(), base.max()]))
    assert reason == "" and abs(v[0]) < 0.3 and v[1] < -1 and v[2] > 1
    zeros = np.concatenate([np.zeros(8), base[:22]])  # 8/30 = 27% zeros
    v, reason = ind.spi(zeros, np.array([100.0]))
    assert np.isnan(v[0]) and reason == "too many zero totals"


def test_spi_not_reported_for_october_and_november():
    out, _ = ind.monthly_indicators(climate_frame())
    assert out.loc[out["month"].isin([10, 11]), "spi3"].isna().all()
    assert out.loc[out["month"].isin([12, 1, 2, 3, 4]) & out["year"].between(1992, 2019), "spi3"].notna().all()


def test_deficit_duration_counts_runs_and_restarts_each_season():
    df = pd.DataFrame({
        "district_id": "A",
        "season": [2000] * 7 + [2001] * 2,
        "below_p20": [True, True, False, True, True, True, False, True, True],
    })
    assert list(ind.deficit_duration(df)) == [1, 2, 0, 1, 2, 3, 0, 1, 2]
    df.loc[7, "season"] = 2001
    df2 = pd.DataFrame({"district_id": "A", "season": [2000, 2000, 2001],
                        "below_p20": [True, True, True]})
    assert list(ind.deficit_duration(df2)) == [1, 2, 1]  # restarts in October


def test_zero_threshold_flagged():
    vals = {}
    for y in range(1990, 2021):
        for m in range(1, 13):
            vals[f"{y}-{m:02d}"] = 0.0 if (m == 10 and y % 3) else 50.0
    out, limits = ind.monthly_indicators(monthly_frame(vals))
    octo = out[out["month"] == 10]
    assert (octo["p20_mm"] == 0).all() and octo["zero_threshold"].all()
    assert not octo["below_p20"].any()
    assert limits["zero_threshold_district_months"] == 1


# --- dekadal deficit -------------------------------------------------------------

def test_dekadal_deficit_switches_to_mm_below_5mm_median():
    rows = []
    for y in range(1991, 2021):
        rows.append(("A", f"{y}-01-1", 40.0))  # wet dekad, median 40
        rows.append(("A", f"{y}-10-1", 2.0))  # dry early dekad, median 2
    rows += [("A", "2021-01-1", 10.0), ("A", "2021-10-1", 0.0)]
    d = pd.DataFrame(rows, columns=["district_id", "period", "rain_agri_mm"])
    out, limits = ind.dekad_indicators(d)
    out = out.set_index("period")
    assert out.loc["2021-01-1", "pct_of_median"] == pytest.approx(25.0)
    assert not out.loc["2021-01-1", "low_climatology"]
    assert np.isnan(out.loc["2021-10-1", "pct_of_median"])
    assert out.loc["2021-10-1", "low_climatology"]
    assert out.loc["2021-10-1", "diff_from_median_mm"] == pytest.approx(-2.0)
    assert limits["low_climatology_district_dekads"] == 1


# --- onset -----------------------------------------------------------------------

def dekad_list(season, values):
    """values for Oct d1 ... Feb d2 (14 dekads); missing ones become NaN."""
    vals = list(values) + [np.nan] * (14 - len(values))
    d = {}
    i = 0
    for y, m in [(season, 10), (season, 11), (season, 12), (season + 1, 1), (season + 1, 2)]:
        for k in (1, 2, 3):
            if m == 2 and k == 3:
                break
            d[(y, m, k)] = vals[i]
            i += 1
    return ind.season_dekads(d, season)


def test_onset_confirmed_after_follow_up():
    dk = dekad_list(2000, [5, 30, 10, 15, 40] + [20] * 9)
    st, od, conf = ind.onset_as_of(dk, date(2001, 4, 30))
    # onset dekad Oct d2; follow-up Oct d3 + Nov d1 = 25 mm, confirmed at the end of Nov d1
    assert st == "confirmed" and od == date(2000, 10, 11) and conf == date(2000, 11, 10)


def test_false_start_is_skipped():
    # 30 mm in Oct d1 but only 5 mm in the next two dekads: not onset
    dk = dekad_list(2000, [30, 2, 3, 26, 12, 9] + [20] * 8)
    st, od, conf = ind.onset_as_of(dk, date(2001, 4, 30))
    assert st == "confirmed" and od == date(2000, 11, 1) and conf == date(2000, 11, 30)


def test_onset_provisional_until_follow_up_complete():
    dk = dekad_list(2000, [5, 5, 5, 30, 15, 10] + [20] * 8)
    assert ind.onset_as_of(dk, date(2000, 10, 31))[0] == "not yet"
    st, od, _ = ind.onset_as_of(dk, date(2000, 11, 30 - 10))  # Nov d1, d2 complete
    assert st == "provisional" and od == date(2000, 11, 1)
    assert ind.onset_as_of(dk, date(2000, 11, 30))[0] == "confirmed"


def test_no_onset_by_end_of_january():
    dk = dekad_list(2000, [10] * 14)
    assert ind.onset_as_of(dk, date(2001, 1, 20))[0] == "not yet"
    assert ind.onset_as_of(dk, date(2001, 2, 28))[0] == "no onset"
    # a late candidate in January d3 is confirmed by February d2
    dk = dekad_list(2000, [10] * 11 + [30, 12, 9])
    st, od, conf = ind.onset_as_of(dk, date(2001, 2, 28))
    assert st == "confirmed" and od == date(2001, 1, 21) and conf == date(2001, 2, 20)


def test_median_onset_counts_no_onset_as_latest():
    rows = [{"district_id": "A", "season": s, "status": "confirmed", "onset_doy": 30.0}
            for s in range(1991, 2006)]
    rows += [{"district_id": "A", "season": s, "status": "no onset", "onset_doy": np.nan}
             for s in range(2006, 2020)]
    m = ind.median_onset(pd.DataFrame(rows))
    assert m["A"] == 30.0  # 15 onsets, 14 no onset: median is still an onset
    rows[0]["status"], rows[1]["status"] = "no onset", "no onset"
    assert np.isnan(ind.median_onset(pd.DataFrame(rows))["A"])  # more than half late


# --- dry spells --------------------------------------------------------------------

def test_dry_spell_lengths_use_real_pentad_lengths():
    p = [(*ind.pentad_bounds(2001, 2, k), v) for k, v in zip(range(1, 7), [10, 2, 1, 8, 3, 0])]
    longest, current = ind.dry_spells(p)
    assert longest == 10  # pentads 2-3: 5 + 5 days
    assert current == 5 + 3  # pentad 5 (21-25) + pentad 6 (26-28 Feb 2001)
    assert np.isnan(ind.dry_spells(p + [(date(2001, 3, 1), date(2001, 3, 5), np.nan)])[0])


def test_build_end_to_end_as_of_each_month():
    """A full synthetic district: onset, delay and dry spell as known each month."""
    rng = np.random.default_rng(3)
    m_rows, d_rows, p_rows = [], [], []
    for y in range(1990, 2022):
        for m in range(1, 13):
            rainy = m in (10, 11, 12, 1, 2, 3, 4)
            for k in (1, 2, 3):
                v = float(rng.gamma(3, 15)) if rainy else 0.0
                if (y, m) == (2021, 1):
                    v = 1.0  # a very dry January 2021
                d_rows.append(("A", f"{y}-{m:02d}-{k}", v))
                if rainy:
                    p_rows += [("A", f"{y}-{m:02d}-{2 * k - 1}", v / 2), ("A", f"{y}-{m:02d}-{2 * k}", v / 2)]
            m_rows.append(("A", f"{y}-{m:02d}", sum(r[2] for r in d_rows[-3:])))
    cols = ["district_id", "period", "rain_agri_mm"]
    mi, di, onsets, limits = ind.build(pd.DataFrame(m_rows, columns=cols),
                                       pd.DataFrame(d_rows, columns=cols),
                                       pd.DataFrame(p_rows, columns=cols))
    jan21 = mi.set_index("period").loc["2021-01"]
    assert jan21["below_p20"] and jan21["deficit_duration_months"] >= 1
    assert jan21["onset_status"] == "confirmed"
    assert jan21["dry_spell_days"] >= 31  # all six January pentads are dry
    assert jan21["current_dry_run_days"] >= 31
    # values never use future data: October rows have no dry spell before onset is confirmed
    octo = mi[mi["month"] == 10]
    assert octo.loc[octo["onset_status"] != "confirmed", "dry_spell_days"].isna().all()
    assert set(onsets["status"]) <= {"confirmed", "no onset", "provisional", "not yet"}


# --- database helpers (no PostgreSQL needed) ------------------------------------------

def test_db_dates_for_dekads_and_pentads():
    from zdw.db import _dates
    d = _dates(pd.DataFrame({"period": ["2024-02-1", "2024-02-3", "2023-02-3"]}), 3, 10, 3)
    assert list(d["start_date"].astype(str)) == ["2024-02-01", "2024-02-21", "2023-02-21"]
    assert list(d["end_date"].astype(str)) == ["2024-02-10", "2024-02-29", "2023-02-28"]
    p = _dates(pd.DataFrame({"period": ["2024-01-5", "2024-01-6", "2024-02-6"]}), 3, 5, 6)
    assert list(p["start_date"].astype(str)) == ["2024-01-21", "2024-01-26", "2024-02-26"]
    assert list(p["end_date"].astype(str)) == ["2024-01-25", "2024-01-31", "2024-02-29"]


def test_db_compare_flags_real_differences_only():
    from zdw.db import compare
    df = pd.DataFrame({
        "py_obs": [100.0, 50.0, 80.0], "sql_obs": [100.0004, 50.0, 80.0],
        "py_p20": [60.0, 50.0005, 70.0], "sql_p20": [60.0, 50.0, 70.0],
        "py_rank": [80.0, 20.0, 60.0], "sql_rank": [80.0, 20.0, 60.0],
        "py_below": [False, True, False], "sql_below": [False, False, False],
        "py_dur": [0, 1, 0], "sql_dur": [0, 0, 2],
    })
    r = compare(df)
    assert r["observed total differs"] == 0  # 0.0004 mm is within tolerance
    assert r["below-P20 flag differs"] == 0  # row 2 sits on the threshold
    assert r["deficit duration differs"] == 1  # row 3 is a real difference


def test_db_load_explains_stale_indicator_file(tmp_path, monkeypatch):
    from zdw import config, db
    monkeypatch.setattr(config, "PROCESSED", tmp_path)
    # an indicators file from before Stage 3: no p10_mm, below_p10, dry_spell_decfeb_days
    pd.DataFrame({"district_id": ["A"], "period": ["2000-01"], "p20_mm": [1.0]}).to_csv(
        tmp_path / "indicators_monthly.csv", index=False)
    with pytest.raises(SystemExit, match="run `python -m zdw.indicators`"):
        db.tables()


def test_build_uses_the_series_it_is_given():
    """Pasture and water indicators come from rain_area_mm, crops from rain_agri_mm."""
    from zdw import indicators as ind
    rng = np.random.default_rng(3)
    months = pd.period_range("1991-01", "2021-12", freq="M").astype(str)
    m = pd.DataFrame({"district_id": "D", "period": months})
    m["rain_agri_mm"] = rng.gamma(2.0, 50.0, len(m))
    m["rain_area_mm"] = m["rain_agri_mm"] * 0.5  # a different series
    a, _ = ind.monthly_indicators(m, (1991, 2020), "rain_agri_mm")
    b, _ = ind.monthly_indicators(m, (1991, 2020), "rain_area_mm")
    assert np.allclose(b["obs_total_mm"].dropna(), 0.5 * a["obs_total_mm"].dropna())
    assert np.allclose(b["percentile_rank"].dropna(), a["percentile_rank"].dropna())  # ranks are scale-free
