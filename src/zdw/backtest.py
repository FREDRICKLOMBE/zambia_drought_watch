"""Expanding-window backtest of the one-month-ahead risk flag (methodology Sections 4-6).

For each test season S (2001-02 to 2025-26):

1. Recompute every indicator with the training seasons (1981-82 to S-1) as
   the base period, so no threshold, SPI fit or median onset sees test data.
2. Build one row per district and target month T (October to April): the
   features known on the alert date (3rd of T, data up to the end of T-1),
   and the label: rainfall in T below the district's training-season 20th
   percentile for that calendar month.
3. Choose the probability cut-off: fit on the training seasons except the
   last 5, pick the cut-off that maximises F1 on those 5, then refit on all
   training seasons.
4. Predict S with the model and both baselines (persistence, climatology).

Data version: archived Preliminary files only exist from January 2025, so
Final data stands in for month T-1 wherever Preliminary data is missing, and
those results are labelled as an optimistic upper bound. If
data/processed/district_prelim_pentad.csv exists, its pentads replace month T-1
wherever all six pentads of that month are available.

Usage:
  python -m zdw.backtest            # writes backtest_*.csv to data/processed/
"""

from __future__ import annotations

import logging
from datetime import date

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

from . import config
from . import indicators as ind

log = logging.getLogger(__name__)
SERIES = config.INDICATOR_SERIES

# Features passed to the model. Each gets a "<name>_missing" flag when it is
# not defined (methodology Section 5).
FEATURES = [
    "target_month", "season_month_index",
    "rain_m1", "rain_m2", "rain_m3",
    "rain_m1_pct_clim", "obs_total_mm", "percentile_rank", "spi3", "below_p20",
    "deficit_duration_months", "dekad1_diff_mm", "dekad2_diff_mm", "dekad3_diff_mm",
    "onset_confirmed", "onset_delay_days", "dry_spell_days", "current_dry_run_days",
    "clim_mean_target_mm", "p20_target_mm", "clim_prob",
]
MISSING_FLAGS = ["obs_total_mm", "percentile_rank", "spi3", "dekad3_diff_mm",
                 "onset_delay_days", "dry_spell_days"]
# Optional extension (Section 5): the same model with district location, and with
# location plus Niño 3.4. Comparing "enso" with "location" isolates what ENSO adds.
LOCATION_FEATURES = ["district_lat", "district_lon"]
ENSO_FEATURES = ["nino34_anom_lag2", "nino34_anom_3mo", "nino34_change_2mo"]
VARIANTS = {
    "rainfall": FEATURES,
    "location": FEATURES + LOCATION_FEATURES,
    "enso": FEATURES + LOCATION_FEATURES + ENSO_FEATURES,
}
MODEL_PARAMS = dict(learning_rate=0.05, max_iter=300, max_leaf_nodes=15, min_samples_leaf=40,
                    l2_regularization=1.0, random_state=config.RANDOM_SEED)


def make_model() -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(**MODEL_PARAMS)


# --- data helpers ---------------------------------------------------------------

def month_table(monthly: pd.DataFrame) -> pd.DataFrame:
    """Wide table of monthly rainfall: index = first day of month, columns = districts."""
    m = monthly[["district_id", "period", SERIES]].copy()
    m["date"] = pd.to_datetime(m["period"].astype(str) + "-01")
    return m.pivot(index="date", columns="district_id", values=SERIES).asfreq("MS")


def single_month_thresholds(wide: pd.DataFrame, base: ind.Base) -> pd.DataFrame:
    """Per district and calendar month: P20, mean and share below P20 of single-month rainfall.

    Only months in `base` are used. Returns rows (district_id, month).
    """
    long = wide.stack(future_stack=True).rename("mm").reset_index()
    long["year"], long["month"] = long["date"].dt.year, long["date"].dt.month
    b = long[base.months(long["year"], long["month"]) & long["mm"].notna()]
    rows = []
    for (did, month), g in b.groupby(["district_id", "month"]):
        v = g["mm"].to_numpy()
        p20 = float(np.percentile(v, config.DEFICIT_PERCENTILE))
        rows.append((did, month, p20, float(v.mean()), float(np.mean(v < p20)), len(v)))
    return pd.DataFrame(rows, columns=["district_id", "month", "p20_mm", "clim_mean_mm",
                                       "clim_prob", "n_base"]).set_index(["district_id", "month"])


def substitute_prelim(monthly, dekads, pentads, prelim_pentads, year: int, month: int):
    """Copies of the three tables with one month replaced by Preliminary pentads.

    Returns None unless all six Preliminary pentads exist for every district.
    """
    if prelim_pentads is None:
        return None
    tag = f"{year}-{month:02d}-"
    pp = prelim_pentads[prelim_pentads["period"].astype(str).str.startswith(tag)]
    counts = pp.groupby("district_id")["period"].nunique()
    if len(counts) == 0 or (counts < 6).any() or len(counts) < monthly["district_id"].nunique():
        return None
    pp = pp.assign(k=pp["period"].str[-1].astype(int))
    new_p = pentads[~pentads["period"].astype(str).str.startswith(tag)]
    new_p = pd.concat([new_p, pp[pentads.columns.intersection(pp.columns)]], ignore_index=True)
    dk = pp.assign(dk=(pp["k"] + 1) // 2).groupby(["district_id", "dk"])[SERIES].sum().reset_index()
    dk["period"] = tag + dk["dk"].astype(str)
    new_d = dekads[~dekads["period"].astype(str).str.startswith(tag)]
    new_d = pd.concat([new_d, dk[["district_id", "period", SERIES]]], ignore_index=True)
    mo = pp.groupby("district_id")[SERIES].sum().reset_index()
    mo["period"] = f"{year}-{month:02d}"
    new_m = monthly[monthly["period"].astype(str) != f"{year}-{month:02d}"]
    new_m = pd.concat([new_m, mo[["district_id", "period", SERIES]]], ignore_index=True)
    return new_m, new_d, new_p


# --- features ---------------------------------------------------------------------

def previous_month(y: int, m: int) -> tuple[int, int]:
    return (y - 1, 12) if m == 1 else (y, m - 1)


def features(targets: pd.DataFrame, wide: pd.DataFrame, mi: pd.DataFrame, di: pd.DataFrame,
             thr: pd.DataFrame) -> pd.DataFrame:
    """Feature rows for (district_id, year, month) targets, using data up to the end of T-1.

    mi and di are the indicator tables (as of each month end) for this fold.
    thr is single_month_thresholds for this fold.
    """
    t = targets.copy()
    prev = [previous_month(y, m) for y, m in zip(t["year"], t["month"])]
    t["m1_year"], t["m1_month"] = [p[0] for p in prev], [p[1] for p in prev]
    m1 = pd.to_datetime(dict(year=t["m1_year"], month=t["m1_month"], day=1))
    stacked = wide.stack(future_stack=True)

    def rain_at(dates):
        idx = pd.MultiIndex.from_arrays([dates, t["district_id"]])
        return stacked.reindex(idx).to_numpy()

    t["rain_m1"] = rain_at(m1)
    t["rain_m2"] = rain_at(m1 - pd.DateOffset(months=1))
    t["rain_m3"] = rain_at(m1 - pd.DateOffset(months=2))
    t["target_month"] = t["month"]
    t["season_month_index"] = t["month"].map({10: 0, 11: 1, 12: 2, 1: 3, 2: 4, 3: 5, 4: 6})

    # indicators as known at the end of T-1 (none for September)
    cols = ["obs_total_mm", "percentile_rank", "spi3", "below_p20", "deficit_duration_months",
            "onset_status", "onset_delay_days", "dry_spell_days", "current_dry_run_days",
            "p20_mm", "p10_mm", "below_p10", "dry_spell_decfeb_days"]
    k = mi.set_index(["district_id", "year", "month"])[cols]
    t = t.join(k, on=["district_id", "m1_year", "m1_month"])  # no overlapping columns
    t = t.rename(columns={"p20_mm": "p20_obs_m1_mm", "p10_mm": "p10_obs_m1_mm"})
    t["onset_confirmed"] = (t["onset_status"] == "confirmed").astype(float)
    t["below_p20"] = t["below_p20"].astype(float)

    # dekadal deficits of T-1 (mm from the median)
    d = di.copy()
    parts = d["period"].astype(str).str.split("-", expand=True).astype(int)
    d["year"], d["month"], d["k"] = parts[0], parts[1], parts[2]
    dw = d.pivot_table(index=["district_id", "year", "month"], columns="k",
                       values="diff_from_median_mm")
    dw.columns = [f"dekad{c}_diff_mm" for c in dw.columns]
    t = t.join(dw, on=["district_id", "m1_year", "m1_month"])

    # climatology of the target month and of T-1 (training seasons only)
    tt = thr.reindex(pd.MultiIndex.from_arrays([t["district_id"], t["month"]]))
    t["p20_target_mm"] = tt["p20_mm"].to_numpy()
    t["clim_mean_target_mm"] = tt["clim_mean_mm"].to_numpy()
    t["clim_prob"] = tt["clim_prob"].to_numpy()
    t1 = thr.reindex(pd.MultiIndex.from_arrays([t["district_id"], t["m1_month"]]))
    t["p20_m1_single_mm"] = t1["p20_mm"].to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        t["rain_m1_pct_clim"] = 100 * t["rain_m1"] / t1["clim_mean_mm"].to_numpy()
    for f in MISSING_FLAGS:
        t[f + "_missing"] = t[f].isna().astype(float)
    return t


def model_matrix(t: pd.DataFrame, feats: list[str] | None = None) -> np.ndarray:
    feats = FEATURES if feats is None else feats
    return t[feats + [f + "_missing" for f in MISSING_FLAGS]].to_numpy(dtype=float)


# --- extension features -----------------------------------------------------------

def district_locations(weights: pd.DataFrame) -> pd.DataFrame:
    """Area-weighted centre of each district from its cell weights (lat, lon in degrees)."""
    from .grid import Grid
    g = Grid.from_bbox()
    w = weights.assign(lat=g.north - (weights["row"] + 0.5) * g.res,
                       lon=g.west + (weights["col"] + 0.5) * g.res)
    a = w.groupby("district_id").apply(
        lambda t: pd.Series({"district_lat": np.average(t["lat"], weights=t["area_weight"]),
                             "district_lon": np.average(t["lon"], weights=t["area_weight"])}),
        include_groups=False)
    return a


def enso_anomalies(nino: pd.DataFrame, S: int, n_seasons: int = config.ENSO_CLIM_SEASONS) -> pd.Series:
    """Niño 3.4 anomaly for every month, against a climatology from seasons S-n to S-1.

    Seasons run October to September here, so the climatology never uses a month
    from the test season S or later.
    """
    n = nino.copy()
    n["season"] = ind.season_of(n["year"], n["month"])
    clim = n[(n["season"] >= S - n_seasons) & (n["season"] <= S - 1)].groupby("month")["nino34_c"].mean()
    anom = n["nino34_c"] - n["month"].map(clim)
    return pd.Series(anom.to_numpy(), index=pd.MultiIndex.from_arrays([n["year"], n["month"]]))


def add_extensions(t: pd.DataFrame, locations: pd.DataFrame | None, anom: pd.Series | None) -> pd.DataFrame:
    """Location and ENSO features. ENSO uses months T-2 to T-4 only (config.ENSO_LAG_MONTHS)."""
    t = t.copy()
    if locations is not None:
        t = t.join(locations, on="district_id")
    if anom is not None:
        target = pd.to_datetime(dict(year=t["year"], month=t["month"], day=1))

        def at(lag):
            d = target - pd.DateOffset(months=lag)
            return anom.reindex(pd.MultiIndex.from_arrays([d.dt.year, d.dt.month])).to_numpy()

        lag = config.ENSO_LAG_MONTHS
        a2, a3, a4 = at(lag), at(lag + 1), at(lag + 2)
        t["nino34_anom_lag2"] = a2
        t["nino34_anom_3mo"] = np.nanmean(np.vstack([a2, a3, a4]), axis=0)
        t["nino34_change_2mo"] = a2 - a4
    return t


def label(t: pd.DataFrame, wide: pd.DataFrame) -> pd.DataFrame:
    """Target rainfall and label; rows with a zero P20 are excluded (Section 2)."""
    tm = pd.to_datetime(dict(year=t["year"], month=t["month"], day=1))
    idx = pd.MultiIndex.from_arrays([tm, t["district_id"]])
    t = t.copy()
    t["target_mm"] = wide.stack(future_stack=True).reindex(idx).to_numpy()
    t["zero_target_threshold"] = t["p20_target_mm"] <= 0
    t["label"] = (t["target_mm"] < t["p20_target_mm"]).astype(float)
    t.loc[t["target_mm"].isna() | t["zero_target_threshold"], "label"] = np.nan
    return t


# --- cut-off ------------------------------------------------------------------------

def f1_at(y: np.ndarray, p: np.ndarray, cut: float) -> float:
    flag = p >= cut
    tp = np.sum(flag & (y == 1))
    fp = np.sum(flag & (y == 0))
    fn = np.sum(~flag & (y == 1))
    return 2 * tp / (2 * tp + fp + fn) if tp else 0.0


def choose_cutoff(y: np.ndarray, p: np.ndarray) -> tuple[float, float]:
    """Cut-off in 0.01 steps that maximises F1; ties go to the higher cut-off."""
    best = (0.5, -1.0)
    for cut in np.round(np.arange(0.01, 1.0, 0.01), 2):
        f = f1_at(y, p, cut)
        if f >= best[1]:
            best = (float(cut), f)
    return best


# --- one fold -------------------------------------------------------------------------

def rainy_targets(districts, first_season: int, last_season: int) -> pd.DataFrame:
    rows = []
    for s in range(first_season, last_season + 1):
        for m in config.RAINY_MONTHS:
            y = s if m >= 10 else s + 1
            rows += [(d, y, m, s) for d in districts]
    return pd.DataFrame(rows, columns=["district_id", "year", "month", "season"])


def fold_tables(monthly, dekads, pentads, base: ind.Base):
    mi, di, _, _ = ind.build(monthly, dekads, pentads, base_years=base)
    wide = month_table(monthly)
    thr = single_month_thresholds(wide, base)
    return mi, di, wide, thr


def run_fold(S: int, monthly, dekads, pentads, prelim=None) -> tuple[pd.DataFrame, dict]:
    """The core rainfall-only model for one test season."""
    tests, infos = run_fold_variants(S, monthly, dekads, pentads, prelim, ("rainfall",))
    return tests["rainfall"], infos["rainfall"]


def run_fold_variants(S: int, monthly, dekads, pentads, prelim=None, variants=("rainfall",),
                      locations=None, nino=None) -> tuple[dict, dict]:
    """Every requested model variant for one test season, sharing the fold's features."""
    rows = fold_rows(S, monthly, dekads, pentads, prelim,
                     locations if any(v != "rainfall" for v in variants) else None,
                     nino if "enso" in variants else None)
    tests, infos = {}, {}
    for v in variants:
        tests[v], infos[v] = fit_predict(S, rows, VARIANTS[v], v)
    return tests, infos


def fold_rows(S: int, monthly, dekads, pentads, prelim=None, locations=None, nino=None) -> pd.DataFrame:
    """Labelled feature rows for every training season and test season S of one fold.

    Thresholds come from the seasons before S only; month T-1 uses Preliminary data
    where all of its pentads are archived. Location and ENSO features are added when
    locations or nino are given.
    """
    base = ind.Base(config.FIRST_TRAIN_SEASON, S - 1, by="season")
    mi, di, wide, thr = fold_tables(monthly, dekads, pentads, base)
    districts = sorted(monthly["district_id"].unique())
    rows = label(features(rainy_targets(districts, config.FIRST_TRAIN_SEASON, S), wide, mi, di, thr), wide)
    rows["data_version"] = "final (stand-in for preliminary)"

    # Preliminary data for T-1 where archived: recompute that month's features
    if prelim is not None:
        parts = []
        for m in config.RAINY_MONTHS:
            y = S if m >= 10 else S + 1
            py, pm = previous_month(y, m)
            sub = substitute_prelim(monthly, dekads, pentads, prelim, py, pm)
            if sub is None:
                continue
            pmi, pdi, pwide, _ = fold_tables(*sub, base)
            tgt = rows[(rows["season"] == S) & (rows["month"] == m)][["district_id", "year", "month", "season"]]
            f = features(tgt, pwide, pmi, pdi, thr)
            f = label(f.drop(columns=[]), wide)  # label uses Final rainfall of T
            f["data_version"] = "preliminary"
            parts.append(f)
        if parts:
            keep = ~((rows["season"] == S) & rows["month"].isin(pd.concat(parts)["month"].unique()))
            rows = pd.concat([rows[keep]] + parts, ignore_index=True)

    return add_extensions(rows, locations, enso_anomalies(nino, S) if nino is not None else None)


def fit_predict(S: int, rows: pd.DataFrame, feats: list[str], variant: str) -> tuple[pd.DataFrame, dict]:
    train = rows[(rows["season"] < S) & rows["label"].notna()]
    test = rows[(rows["season"] == S)].copy()

    # 1-3: cut-off from the last VALIDATION_SEASONS training seasons
    v0 = S - config.VALIDATION_SEASONS
    inner, val = train[train["season"] < v0], train[train["season"] >= v0]
    m_inner = make_model().fit(model_matrix(inner, feats), inner["label"].to_numpy())
    cut, val_f1 = choose_cutoff(val["label"].to_numpy(),
                                m_inner.predict_proba(model_matrix(val, feats))[:, 1])
    model = make_model().fit(model_matrix(train, feats), train["label"].to_numpy())

    # 4: predictions and baselines
    test["prob_model"] = model.predict_proba(model_matrix(test, feats))[:, 1]
    test["cutoff"] = cut
    test["flag_model"] = test["prob_model"] >= cut
    test["prob_climatology"] = test["clim_prob"]
    # persistence: T-1 single month below its own P20; no flag when T-1 is not a rainy month
    m1_rainy = test["m1_month"].isin(config.RAINY_MONTHS)
    test["flag_persistence"] = m1_rainy & (test["rain_m1"] < test["p20_m1_single_mm"]) & \
        (test["p20_m1_single_mm"] > 0)
    test["fold"] = S
    test["issue_date"] = [date(y, m, config.ALERT_ISSUE_DAY) for y, m in zip(test["year"], test["month"])]
    info = {"variant": variant, "fold": S, "season": ind.season_label(S), "n_train": len(train), "n_test": int(test["label"].notna().sum()),
            "train_event_rate": float(train["label"].mean()), "cutoff": cut, "validation_f1": val_f1,
            "data_version": ", ".join(sorted(test["data_version"].unique()))}
    log.info("fold %s [%s]: train %d rows, cut-off %.2f (validation F1 %.3f)",
             info["season"], variant, len(train), cut, val_f1)
    return test, info


PRED_COLS = ["fold", "district_id", "season", "year", "month", "issue_date", "data_version",
             "target_mm", "p20_target_mm", "label", "prob_model", "cutoff", "flag_model",
             "prob_climatology", "flag_persistence", "rain_m1", "p20_m1_single_mm"]


def run(monthly, dekads, pentads, prelim=None, first=config.FIRST_TEST_SEASON,
        last=config.LAST_TEST_SEASON) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The core rainfall-only backtest."""
    out = run_variants(monthly, dekads, pentads, prelim, ("rainfall",), first=first, last=last)
    return out["rainfall"]


def run_variants(monthly, dekads, pentads, prelim=None, variants=("rainfall",), locations=None,
                 nino=None, first=config.FIRST_TEST_SEASON,
                 last=config.LAST_TEST_SEASON) -> dict[str, tuple[pd.DataFrame, pd.DataFrame]]:
    preds = {v: [] for v in variants}
    folds = {v: [] for v in variants}
    for S in range(first, last + 1):
        tests, infos = run_fold_variants(S, monthly, dekads, pentads, prelim, variants, locations, nino)
        for v in variants:
            preds[v].append(tests[v])
            folds[v].append(infos[v])
    out = {}
    for v in variants:
        p = pd.concat(preds[v], ignore_index=True)
        p["season"] = p["season"].map(ind.season_label)
        out[v] = (p[PRED_COLS], pd.DataFrame(folds[v]))
    return out


def suffix(variant: str) -> str:
    """File-name suffix: the core model keeps the original names."""
    return "" if variant == "rainfall" else f"_{variant}"


def main(argv=None) -> None:
    import argparse

    from . import evaluate
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", default="rainfall",
                    help="comma-separated variants: rainfall (core), location, enso. "
                         "Example: --models rainfall,location,enso")
    a = ap.parse_args(argv)
    variants = tuple(dict.fromkeys(x.strip() for x in a.models.split(",") if x.strip()))
    unknown = set(variants) - set(VARIANTS)
    if unknown:
        raise SystemExit(f"unknown model variant(s): {', '.join(sorted(unknown))}")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    P = config.PROCESSED
    monthly = pd.read_csv(P / "district_monthly.csv")
    dekads = pd.read_csv(P / "district_dekad.csv")
    pentads = pd.read_csv(P / "district_pentad.csv")
    prelim_path = P / "district_prelim_pentad.csv"
    prelim = pd.read_csv(prelim_path) if prelim_path.exists() else None
    if prelim is None:
        log.info("no %s: Final data stands in for Preliminary everywhere", prelim_path.name)
    locations = nino = None
    if any(v != "rainfall" for v in variants):
        locations = district_locations(pd.read_csv(P / "district_cell_weights.csv"))
    if "enso" in variants:
        path = P / "nino34_monthly.csv"
        if not path.exists():
            raise SystemExit(f"no {path.name}: run `python -m zdw.enso` first")
        nino = pd.read_csv(path)
    out = run_variants(monthly, dekads, pentads, prelim, variants, locations, nino)
    for v, (preds, folds) in out.items():
        preds.to_csv(P / f"backtest_predictions{suffix(v)}.csv", index=False, float_format="%.5f")
        folds.to_csv(P / f"backtest_folds{suffix(v)}.csv", index=False, float_format="%.4f")
        log.info("wrote backtest_predictions%s.csv (%d rows)", suffix(v), len(preds))
    evaluate.main_variants({v: p for v, (p, _) in out.items()}, monthly, dekads, pentads)


if __name__ == "__main__":
    main()
