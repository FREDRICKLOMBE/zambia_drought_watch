"""Stage 3c: a simple ENSO-informed model, as fixed in methodology Section 6 (Stage 3c plan).

Two logistic regressions on the same folds, features known on the alert date and
data rules as the Stage 3 backtest:

  3c-A rainfall:        logit of the climatological probability; percentile rank of the
                        observed deficit total at the end of T-1 (missing in October:
                        filled with 50 and flagged); the below-P20 flag; T-1 rainfall as a
                        percentage of its training mean (capped at 300%; missing: 100 and
                        flagged); target-month indicators; the south-west indicator
  3c-B rainfall + ENSO: 3c-A plus the mean Nino 3.4 anomaly over T-4 to T-2, that anomaly
                        x south-west, and that anomaly x a December-March target

Both: L2 penalty, C = 1.0, lbfgs, no class weights, features standardised on each
fold's training rows, fitted on all rainy-season targets. Flags at a fixed 0.30.
Nothing is tuned.

Primary test (December-March targets): H1, 3c-B's Brier skill score > 0; H2, 3c-B's
Brier score below 3c-A's. Both by 95% season-bootstrap interval lower bounds.

Usage:
  python -m zdw.stage3c      # writes stage3c_* files to data/processed/
"""

from __future__ import annotations

import logging
from datetime import date

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from . import backtest as bt
from . import config
from . import evaluate as ev
from . import indicators as ind

log = logging.getLogger(__name__)

SOUTH_WEST = ("Southern", "Western", "Lusaka", "Central")  # fixed in the plan
PEAK_MONTHS = (12, 1, 2, 3)  # December-March
CUTOFF = 0.30  # fixed in the plan
C = 1.0
TARGET_MONTHS = config.RAINY_MONTHS  # Oct-Apr; October is the reference category
MODELS = {"3c-A": "rainfall", "3c-B": "rainfall + ENSO"}


def design(rows: pd.DataFrame, south_west: set[str], enso: bool) -> pd.DataFrame:
    """The plan's features for each row. rows come from backtest.fold_rows with nino given."""
    X = pd.DataFrame(index=rows.index)
    cp = rows["clim_prob"].clip(0.01, 0.99)
    X["logit_clim"] = np.log(cp / (1 - cp))
    pr = rows["percentile_rank"]
    X["pct_rank_m1"] = pr.fillna(50.0)
    X["pct_rank_missing"] = pr.isna().astype(float)
    X["below_p20_m1"] = rows["below_p20"].fillna(0.0).astype(float)
    pc = rows["rain_m1_pct_clim"].replace([np.inf, -np.inf], np.nan).clip(upper=300.0)
    X["rain_m1_pct_clim"] = pc.fillna(100.0)
    X["rain_m1_pct_missing"] = pc.isna().astype(float)
    for m in TARGET_MONTHS[1:]:
        X[f"month_{m:02d}"] = (rows["month"] == m).astype(float)
    sw = rows["district_id"].isin(south_west).astype(float)
    X["south_west"] = sw
    if enso:
        e = rows["nino34_anom_3mo"]
        if e.isna().any():
            raise ValueError(f"{int(e.isna().sum())} rows have no Nino 3.4 anomaly")
        X["nino34_3mo"] = e
        X["nino34_x_south_west"] = e * sw
        X["nino34_x_dec_mar"] = e * rows["month"].isin(PEAK_MONTHS).astype(float)
    return X


def fit_predict(S: int, rows: pd.DataFrame, south_west: set[str], enso: bool) -> tuple[pd.DataFrame, pd.Series]:
    """Test-season predictions, and the coefficients per standardised unit."""
    train = rows[(rows["season"] < S) & rows["label"].notna()]
    test = rows[rows["season"] == S].copy()
    Xtr, Xte = design(train, south_west, enso), design(test, south_west, enso)
    scaler = StandardScaler().fit(Xtr)
    model = LogisticRegression(C=C, solver="lbfgs", max_iter=2000)
    model.fit(scaler.transform(Xtr), train["label"].to_numpy())
    test["prob_model"] = model.predict_proba(scaler.transform(Xte))[:, 1]
    test["cutoff"] = CUTOFF
    test["flag_model"] = test["prob_model"] >= CUTOFF
    test["prob_climatology"] = test["clim_prob"]
    m1_rainy = test["m1_month"].isin(config.RAINY_MONTHS)
    test["flag_persistence"] = m1_rainy & (test["rain_m1"] < test["p20_m1_single_mm"]) & \
        (test["p20_m1_single_mm"] > 0)
    test["fold"] = S
    test["issue_date"] = [date(y, m, config.ALERT_ISSUE_DAY) for y, m in zip(test["year"], test["month"])]
    test["south_west"] = test["district_id"].isin(south_west)
    return test, pd.Series(model.coef_[0], index=Xtr.columns)


PRED_COLS = bt.PRED_COLS + ["south_west", "nino34_anom_3mo"]


def run(monthly, dekads, pentads, prelim, nino, south_west: set[str],
        first=config.FIRST_TEST_SEASON, last=config.LAST_TEST_SEASON):
    preds = {k: [] for k in MODELS}
    coefs = []
    for S in range(first, last + 1):
        rows = bt.fold_rows(S, monthly, dekads, pentads, prelim, None, nino)
        for k, enso in (("3c-A", False), ("3c-B", True)):
            t, c = fit_predict(S, rows, south_west, enso)
            preds[k].append(t)
            coefs.append(c.rename(f"{k} {ind.season_label(S)}"))
        log.info("fold %s done", ind.season_label(S))
    out = {}
    for k in MODELS:
        p = pd.concat(preds[k], ignore_index=True)
        p["season"] = p["season"].map(ind.season_label)
        out[k] = p[PRED_COLS]
    return out, pd.concat(coefs, axis=1).T


def subsets(p: pd.DataFrame) -> dict[str, pd.DataFrame]:
    peak = p["month"].isin(PEAK_MONTHS)
    return {
        "December-March (primary)": p[peak],
        "December-March, south-west": p[peak & p["south_west"]],
        "December-March, rest of Zambia": p[peak & ~p["south_west"]],
        "all targets (October-April)": p,
        f"case study {ind.season_label(config.CASE_STUDY_SEASON)}": p[p["fold"] == config.CASE_STUDY_SEASON],
        "preliminary data only": p[p["data_version"] == "preliminary"],
    }


def evaluate(preds: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, dict]:
    rows = []
    for k, p in preds.items():
        for name, sub in subsets(p).items():
            if sub["label"].notna().sum() == 0:
                continue
            m = ev.metrics(sub, name)
            m["model"] = k
            rows.append(m)
    met = pd.DataFrame(rows)
    peak = {k: p[p["month"].isin(PEAK_MONTHS)] for k, p in preds.items()}
    # paired: a = 3c-B, b = 3c-A; bss_difference > 0 means 3c-B has the lower Brier score
    paired = {
        "December-March (primary)": ev.paired_difference(peak["3c-B"], peak["3c-A"]),
        "December-March, south-west": ev.paired_difference(
            peak["3c-B"][peak["3c-B"]["south_west"]], peak["3c-A"][peak["3c-A"]["south_west"]]),
        "all targets (October-April)": ev.paired_difference(preds["3c-B"], preds["3c-A"]),
    }
    return met, paired


def enso_seasons(nino: pd.DataFrame, first=config.FIRST_TEST_SEASON, last=config.LAST_TEST_SEASON) -> pd.DataFrame:
    """December-February mean Nino 3.4 anomaly per test season, against 1991-2020 (descriptive only)."""
    n = nino.copy()
    clim = n[n["year"].between(config.BASE_FIRST_YEAR, config.BASE_LAST_YEAR)].groupby("month")["nino34_c"].mean()
    n["anom"] = n["nino34_c"] - n["month"].map(clim)
    out = []
    for s in range(first, last + 1):
        v = n[((n["year"] == s) & (n["month"] == 12)) | ((n["year"] == s + 1) & n["month"].isin([1, 2]))]["anom"]
        a = float(v.mean())
        phase = "El Niño" if a >= 0.5 else "La Niña" if a <= -0.5 else "neutral"
        out.append({"season": ind.season_label(s), "djf_anomaly_c": a, "phase": phase})
    return pd.DataFrame(out)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    P = config.PROCESSED
    monthly = pd.read_csv(P / "district_monthly.csv")
    dekads = pd.read_csv(P / "district_dekad.csv")
    pentads = pd.read_csv(P / "district_pentad.csv")
    prelim_path = P / "district_prelim_pentad.csv"
    prelim = pd.read_csv(prelim_path) if prelim_path.exists() else None
    nino = pd.read_csv(P / "nino34_monthly.csv")
    s = pd.read_csv(P / "district_cropland_summary.csv")
    sw = set(s.loc[s["province"].isin(SOUTH_WEST), "district_id"])
    preds, coefs = run(monthly, dekads, pentads, prelim, nino, sw)
    for k, p in preds.items():
        p.to_csv(P / f"stage3c_predictions_{k[-1]}.csv", index=False, float_format="%.5f")
    coefs.to_csv(P / "stage3c_coefficients.csv", float_format="%.4f")
    met, paired = evaluate(preds)
    met.to_csv(P / "stage3c_metrics.csv", index=False, float_format="%.4f")
    pd.DataFrame([{"subset": k, **{a: (v if not isinstance(v, tuple) else f"{v[0]:.4f} to {v[1]:.4f}")
                                   for a, v in d.items()}} for k, d in paired.items()]).to_csv(
        P / "stage3c_paired.csv", index=False, float_format="%.4f")
    enso_seasons(nino).to_csv(P / "stage3c_enso_seasons.csv", index=False, float_format="%.3f")
    log.info("wrote stage3c_* files to %s", P)


if __name__ == "__main__":
    main()
