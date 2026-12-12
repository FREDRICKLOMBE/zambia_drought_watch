"""Evaluate the backtest and replay 2023-24 (methodology Sections 6, 7 and 9).

Reads data/processed/backtest_predictions.csv (from zdw.backtest) and writes:

  backtest_metrics.csv      metrics per subset, with 95% season-bootstrap CIs
  backtest_reliability.csv  reliability table (predicted vs observed frequency)
  replay_2023_24.csv        alert level per district and month in 2023-24
  replay_lead_times.csv     first Watch / Warning / Alert per district, and
                            weeks before the national declaration (29 Feb 2024)
  backtest_summary.md       a short report of the above

Usage:
  python -m zdw.evaluate    # after python -m zdw.backtest
"""

from __future__ import annotations

import logging
from datetime import date

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from . import config
from . import indicators as ind

log = logging.getLogger(__name__)


# --- metrics ---------------------------------------------------------------------

def flag_counts(y: np.ndarray, flag: np.ndarray) -> dict:
    y, flag = y.astype(bool), flag.astype(bool)
    tp, fp = int(np.sum(flag & y)), int(np.sum(flag & ~y))
    fn, tn = int(np.sum(~flag & y)), int(np.sum(~flag & ~y))
    precision = tp / (tp + fp) if tp + fp else np.nan
    recall = tp / (tp + fn) if tp + fn else np.nan
    f1 = 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else np.nan
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": precision, "recall": recall, "f1": f1}


def season_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Per-season sums from which every bootstrapped metric can be rebuilt."""
    y = df["label"].to_numpy(bool)
    out = pd.DataFrame({
        "season": df["season"],
        "m_tp": df["flag_model"] & y, "m_fp": df["flag_model"] & ~y, "m_fn": ~df["flag_model"] & y,
        "p_tp": df["flag_persistence"] & y, "p_fp": df["flag_persistence"] & ~y,
        "p_fn": ~df["flag_persistence"] & y,
        "se_m": (df["prob_model"] - y) ** 2, "se_c": (df["prob_climatology"] - y) ** 2,
    })
    return out.groupby("season").sum(numeric_only=False).astype(float)


def from_sums(s: np.ndarray, cols: list[str]) -> dict:
    """F1 (model, persistence), their difference, and BSS from summed season stats."""
    c = {k: s[..., i] for i, k in enumerate(cols)}
    with np.errstate(divide="ignore", invalid="ignore"):
        f1_m = 2 * c["m_tp"] / (2 * c["m_tp"] + c["m_fp"] + c["m_fn"])
        f1_p = 2 * c["p_tp"] / (2 * c["p_tp"] + c["p_fp"] + c["p_fn"])
        bss = 1 - c["se_m"] / c["se_c"]
    return {"f1_model": f1_m, "f1_persistence": f1_p, "f1_difference": f1_m - f1_p, "bss": bss}


def bootstrap(df: pd.DataFrame, reps: int = config.BOOTSTRAP_REPS,
              seed: int = config.RANDOM_SEED) -> dict:
    """95% CIs by resampling whole seasons with replacement (Section 6)."""
    st = season_stats(df)
    n = len(st)
    if n < 2:
        return {}
    rng = np.random.default_rng(seed)
    counts = rng.multinomial(n, np.full(n, 1 / n), size=reps)  # reps x seasons
    sums = counts @ st.to_numpy()
    res = from_sums(sums, list(st.columns))
    return {k: (float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))) for k, v in res.items()}


def metrics(df: pd.DataFrame, name: str) -> dict:
    df = df[df["label"].notna()]
    y = df["label"].to_numpy(bool)
    m = flag_counts(y, df["flag_model"].to_numpy())
    p = flag_counts(y, df["flag_persistence"].to_numpy())
    bs_m = float(np.mean((df["prob_model"] - y) ** 2))
    bs_c = float(np.mean((df["prob_climatology"] - y) ** 2))
    out = {
        "subset": name, "seasons": df["season"].nunique(), "district_months": len(df),
        "events": int(y.sum()), "event_rate": float(y.mean()),
        "model_precision": m["precision"], "model_recall": m["recall"], "model_f1": m["f1"],
        "model_missed_events": m["fn"], "model_false_alerts": m["fp"],
        "persistence_precision": p["precision"], "persistence_recall": p["recall"],
        "persistence_f1": p["f1"], "persistence_missed_events": p["fn"],
        "persistence_false_alerts": p["fp"],
        "f1_difference": m["f1"] - p["f1"],
        # flagging every month: the floor any useful flag must beat
        "always_flag_f1": float(2 * y.mean() / (1 + y.mean())) if len(y) else np.nan,
        "model_share_flagged": float(df["flag_model"].mean()),
        "brier_model": bs_m, "brier_climatology": bs_c, "bss": 1 - bs_m / bs_c,
        "pr_auc_model": float(average_precision_score(y, df["prob_model"])) if y.any() else np.nan,
    }
    ci = bootstrap(df)
    for k in ("f1_model", "f1_persistence", "f1_difference", "bss"):
        lo, hi = ci.get(k, (np.nan, np.nan))
        out[f"{k}_ci_low"], out[f"{k}_ci_high"] = lo, hi
    out["beats_baselines"] = bool(ci) and out["f1_difference_ci_low"] > 0 and out["bss_ci_low"] > 0
    out["beats_always_flag"] = bool(ci) and out["f1_model_ci_low"] > out["always_flag_f1"]
    return out


def subsets(p: pd.DataFrame) -> dict[str, pd.DataFrame]:
    first = p["fold"]
    e0, e1 = config.EARLY_FOLDS
    return {
        "all test seasons": p,
        "without October targets": p[p["month"] != 10],
        f"early folds ({ind.season_label(e0)} to {ind.season_label(e1)})": p[first.between(e0, e1)],
        f"later folds ({ind.season_label(e1 + 1)} onwards)": p[first > e1],
        f"case study {ind.season_label(config.CASE_STUDY_SEASON)}": p[first == config.CASE_STUDY_SEASON],
        "preliminary data only": p[p["data_version"] == "preliminary"],
    }


def reliability(p: pd.DataFrame, bins: int = 10) -> pd.DataFrame:
    p = p[p["label"].notna()]
    edges = np.linspace(0, 1, bins + 1)
    b = np.clip(np.digitize(p["prob_model"], edges) - 1, 0, bins - 1)
    g = p.assign(bin=b).groupby("bin")
    out = pd.DataFrame({"bin_low": edges[:-1], "bin_high": edges[1:]})
    out = out.join(g["prob_model"].mean().rename("mean_predicted"))
    out = out.join(g["label"].mean().rename("observed_frequency"))
    out = out.join(g.size().rename("n"))
    return out


# --- 2023-24 replay (Sections 7 and 9) ---------------------------------------------

def replay(preds: pd.DataFrame, operational: pd.DataFrame,
           season: int = config.CASE_STUDY_SEASON) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Alert level for each district and target month of the case-study season.

    Observed conditions come from the operational indicators (1991-2020 base,
    Section 2) at the end of T-1; the model flag comes from the backtest fold
    for that season, trained only on earlier seasons.
    """
    r = preds[preds["fold"] == season].copy()
    r["m1_year"] = np.where(r["month"] == 1, r["year"] - 1, r["year"])
    r["m1_month"] = np.where(r["month"] == 1, 12, r["month"] - 1)
    op = operational.set_index(["district_id", "year", "month"])[
        ["window", "obs_total_mm", "p20_mm", "p10_mm", "below_p20", "below_p10",
         "deficit_duration_months", "dry_spell_decfeb_days", "onset_status"]]
    r = r.join(op, on=["district_id", "m1_year", "m1_month"])
    below20 = r["below_p20"].fillna(False).astype(bool)
    below10 = r["below_p10"].fillna(False).astype(bool)
    runs = r["deficit_duration_months"].fillna(0) >= 2
    spell = r["dry_spell_decfeb_days"].fillna(0) >= 20
    model = r["flag_model"].astype(bool)
    warning = below10 | runs | spell
    r["watch"] = below20 | model
    r["watch_observed"] = below20  # Watch from the observed deficit alone
    r["warning"] = warning
    r["alert"] = warning & model
    r["level"] = np.select([r["alert"], r["warning"], r["watch"]], ["Alert", "Warning", "Watch"], "None")

    def triggers(row):
        t = []
        if row["below_p20"] is True or row["below_p20"] == 1:
            t.append("observed deficit < P20")
        if row["below_p10"] is True or row["below_p10"] == 1:
            t.append("observed deficit < P10")
        if (row["deficit_duration_months"] or 0) >= 2:
            t.append(f"{int(row['deficit_duration_months'])} months below P20")
        if (row["dry_spell_decfeb_days"] or 0) >= 20:
            t.append(f"dry spell {int(row['dry_spell_decfeb_days'])} days (Dec-Feb)")
        if row["flag_model"]:
            t.append(f"model risk {row['prob_model']:.2f}")
        return "; ".join(t)

    r["triggers"] = r.apply(triggers, axis=1)
    decl = date.fromisoformat(config.NATIONAL_DECLARATION)
    lead = []
    for did, g in r.sort_values("issue_date").groupby("district_id"):
        row = {"district_id": did}
        for lvl in ("watch", "watch_observed", "warning", "alert"):
            first = g.loc[g[lvl], "issue_date"]
            d = first.iloc[0] if len(first) else None
            row[f"first_{lvl}"] = d
            row[f"{lvl}_weeks_before_declaration"] = round((decl - d).days / 7, 1) if d else np.nan
        lead.append(row)
    cols = ["district_id", "season", "year", "month", "issue_date", "data_version", "level",
            "triggers", "window", "obs_total_mm", "p20_mm", "p10_mm", "deficit_duration_months",
            "dry_spell_decfeb_days", "onset_status", "prob_model", "flag_model", "cutoff",
            "target_mm", "p20_target_mm", "label"]
    return r[cols].sort_values(["district_id", "issue_date"]), pd.DataFrame(lead)


# --- report --------------------------------------------------------------------------

def fmt(x, ci=None, pct=False):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "n/a"
    s = f"{x:.3f}"
    if ci and not np.isnan(ci[0]):
        s += f" ({ci[0]:.3f} to {ci[1]:.3f})"
    return s


def summary(m: pd.DataFrame, folds: pd.DataFrame | None, lead: pd.DataFrame,
            rel: pd.DataFrame) -> str:
    a = m.iloc[0]
    upper = (folds is None) or (folds["data_version"].str.contains("final").any())
    lines = ["# Stage 3 backtest results", ""]
    if upper:
        lines += ["> **Optimistic upper bound.** Archived Preliminary data does not exist for most test "
                  "seasons, so Final data stands in for month T-1 (methodology Section 4).", ""]
    verdict = ("**The model beats both baselines**" if a["beats_baselines"] else
               "**The model does not clearly beat the baselines**")
    floor = (f"Flagging every month would score F1 {a['always_flag_f1']:.3f}; the model flagged "
             f"{a['model_share_flagged']:.0%} of district-months"
             + (" and its F1 interval does not clear that floor, so its flag is no better than "
                "flagging everything." if not a["beats_always_flag"] else "."))
    lines += [f"{verdict} over all test seasons: F1 difference vs persistence "
              f"{fmt(a['f1_difference'], (a['f1_difference_ci_low'], a['f1_difference_ci_high']))}, "
              f"Brier skill score vs climatology {fmt(a['bss'], (a['bss_ci_low'], a['bss_ci_high']))}. "
              "Both 95% intervals (season bootstrap) must be above 0 to count as beating the baselines "
              "(Section 6).", "", floor, "",
              "| Subset | Seasons | Events | Model F1 (95% CI) | Persistence F1 | BSS (95% CI) | "
              "Missed (model / persistence) | False alerts (model / persistence) | Beats baselines |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for _, r in m.iterrows():
        if r["district_months"] == 0:
            continue
        lines.append(
            f"| {r['subset']} | {r['seasons']} | {r['events']} | "
            f"{fmt(r['model_f1'], (r['f1_model_ci_low'], r['f1_model_ci_high']))} | "
            f"{fmt(r['persistence_f1'])} | {fmt(r['bss'], (r['bss_ci_low'], r['bss_ci_high']))} | "
            f"{r['model_missed_events']} / {r['persistence_missed_events']} | "
            f"{r['model_false_alerts']} / {r['persistence_false_alerts']} | "
            f"{'yes' if r['beats_baselines'] else 'no'} |")
    if len(lead):
        decl = config.NATIONAL_DECLARATION
        lines += ["", f"## 2023-24 replay: lead time before the national declaration ({decl})", ""]
        names = {"watch": "Watch (any trigger)", "watch_observed": "Watch from the observed deficit only",
                 "warning": "Warning", "alert": "Alert"}
        for lvl in ("watch", "watch_observed", "warning", "alert"):
            w = lead[f"{lvl}_weeks_before_declaration"]
            n = int(w.notna().sum())
            before = int((w > 0).sum())
            med = f"{w[w.notna()].median():.1f}" if n else "n/a"
            lines.append(f"- **{names[lvl]}**: reached in {n} of {len(lead)} districts; "
                         f"{before} before the declaration; median {med} weeks before it "
                         "(negative = after).")
        if a["model_share_flagged"] > 0.5:
            lines += ["", f"The model flag was on for {a['model_share_flagged']:.0%} of test district-months, "
                      "so Watch and Alert lead times mostly reflect an always-on flag. The observed-deficit "
                      "and Warning lead times are the informative ones."]
    lines += ["", "## Reliability", "", "| Predicted probability | Mean predicted | Observed frequency | n |",
              "| --- | --- | --- | --- |"]
    for _, r in rel.dropna(subset=["n"]).iterrows():
        lines.append(f"| {r['bin_low']:.1f}-{r['bin_high']:.1f} | {r['mean_predicted']:.3f} | "
                     f"{r['observed_frequency']:.3f} | {int(r['n'])} |")
    return "\n".join(lines) + "\n"


def main_from(preds: pd.DataFrame, monthly, dekads, pentads, folds: pd.DataFrame | None = None) -> None:
    P = config.PROCESSED
    preds = preds.copy()
    preds["issue_date"] = pd.to_datetime(preds["issue_date"]).dt.date
    preds["flag_model"] = preds["flag_model"].astype(bool)
    preds["flag_persistence"] = preds["flag_persistence"].astype(bool)
    m = pd.DataFrame([metrics(df, name) for name, df in subsets(preds).items() if len(df)])
    m.to_csv(P / "backtest_metrics.csv", index=False, float_format="%.4f")
    rel = reliability(preds)
    rel.to_csv(P / "backtest_reliability.csv", index=False, float_format="%.4f")
    operational, _, _, _ = ind.build(monthly, dekads, pentads)
    rp, lead = replay(preds, operational)
    names = monthly.drop_duplicates("district_id").set_index("district_id")
    for t in (rp, lead):
        for c in ("district_name", "province"):
            if c in names:
                t.insert(1, c, t["district_id"].map(names[c]))
    rp.to_csv(P / "replay_2023_24.csv", index=False, float_format="%.3f")
    lead.to_csv(P / "replay_lead_times.csv", index=False)
    if folds is None and (P / "backtest_folds.csv").exists():
        folds = pd.read_csv(P / "backtest_folds.csv")
    (P / "backtest_summary.md").write_text(summary(m, folds, lead, rel), encoding="utf-8")
    log.info("wrote backtest_metrics.csv, backtest_reliability.csv, replay_2023_24.csv, "
             "replay_lead_times.csv and backtest_summary.md")
    a = m.iloc[0]
    log.info("all test seasons: model F1 %.3f vs persistence %.3f; BSS %.3f; beats baselines: %s",
             a["model_f1"], a["persistence_f1"], a["bss"], a["beats_baselines"])


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    P = config.PROCESSED
    main_from(pd.read_csv(P / "backtest_predictions.csv"), pd.read_csv(P / "district_monthly.csv"),
              pd.read_csv(P / "district_dekad.csv"), pd.read_csv(P / "district_pentad.csv"))


if __name__ == "__main__":
    main()
