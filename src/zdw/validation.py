"""Validate the 2023-24 alert replay against the districts declared drought-affected.

The weak validation label of methodology Section 8: the government's list of 84 of
116 districts affected by the 2023-24 drought (DMMU Food Security Drought Response
Plan, April 2024, map "People in need of humanitarian support", page 3; report R002).
The list is in data/reference/declared_districts_2024.csv.

For each alert level, a district counts as flagged if it reached that level by the cut-off
date. Two cut-offs are used: the national declaration (alerts issued up to 29 February
2024) and the end of the season (all replay alerts, to April 2024).

Writes data/processed/validation_2023_24.csv (one row per district) and
validation_summary.md (hits, misses, false alerts, probability of detection, false
alarm ratio and lead time for each level and cut-off).

Usage:
  python -m zdw.validation
"""

from __future__ import annotations

import logging
import sys
from datetime import date

import numpy as np
import pandas as pd

from . import config

log = logging.getLogger(__name__)
DECLARED = config.REFERENCE / "declared_districts_2024.csv"
LEVELS = ("watch", "warning", "alert")
NAMES = {"watch": "Watch", "warning": "Warning", "alert": "Alert"}


def load_declared(path=DECLARED) -> pd.DataFrame:
    d = pd.read_csv(path, dtype=str, keep_default_na=False)
    bad = set(d["declared_affected"]) - {"yes", "no"}
    if bad:
        raise SystemExit(f"{path.name}: declared_affected must be yes or no, found {sorted(bad)}")
    return d


def by_district(lead: pd.DataFrame, declared: pd.DataFrame, names: pd.DataFrame) -> pd.DataFrame:
    """One row per district: declared or not, and the first date of each level."""
    df = names.merge(declared[["district_name", "declared_affected", "people_in_need_class"]],
                     on="district_name", how="left")
    missing = df[df["declared_affected"].isna()]
    if len(missing):
        raise SystemExit("not in the declared list: " + ", ".join(missing["district_name"]))
    df = df.merge(lead[["district_id"] + [f"first_{l}" for l in LEVELS]], on="district_id", how="left")
    for l in LEVELS:
        df[f"first_{l}"] = pd.to_datetime(df[f"first_{l}"], errors="coerce").dt.date
    return df


def contingency(df: pd.DataFrame, level: str, cutoff: date | None) -> dict:
    """Hits, misses and false alerts for one level, flagged = reached by the cut-off."""
    first = df[f"first_{level}"]
    flagged = first.map(lambda d: d is not None and not pd.isna(d) and (cutoff is None or d <= cutoff))
    obs = df["declared_affected"] == "yes"
    hits, misses = int((flagged & obs).sum()), int((~flagged & obs).sum())
    false_al, correct_neg = int((flagged & ~obs).sum()), int((~flagged & ~obs).sum())
    decl = date.fromisoformat(config.NATIONAL_DECLARATION)
    lead = [(decl - d).days / 7 for d, f, o in zip(first, flagged, obs) if f and o]
    return {
        "level": NAMES[level], "cutoff": "declaration (29 Feb 2024)" if cutoff else "end of season (Apr 2024)",
        "hits": hits, "misses": misses, "false_alerts": false_al, "correct_negatives": correct_neg,
        "pod": hits / (hits + misses) if hits + misses else np.nan,
        "far": false_al / (hits + false_al) if hits + false_al else np.nan,
        "median_weeks_before_declaration": float(np.median(lead)) if lead else np.nan,
    }


def summary(df: pd.DataFrame, table: pd.DataFrame) -> str:
    n_dec = int((df["declared_affected"] == "yes").sum())
    lines = [
        "# 2023-24 alerts against the declared drought districts", "",
        f"Validation label: {n_dec} of {len(df)} districts declared drought-affected (DMMU Food Security "
        "Drought Response Plan, April 2024, page 3 map; report R002). This is a weak label: it reflects the "
        "government's assessment of impacts, not rainfall alone, and it is one list among several (other "
        "sources give 84 of 117 or 89 districts).", "",
        "Probability of detection (POD) = hits / declared districts. False alarm ratio (FAR) = false alerts / "
        "flagged districts. A false alert is a district that reached the level but was not declared.", "",
        "| Level | Cut-off | Hits | Misses | False alerts | Correct negatives | POD | FAR | Median weeks before declaration (hits) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    f = lambda v, p=2: "" if pd.isna(v) else f"{v:.{p}f}"  # noqa: E731
    for _, r in table.iterrows():
        lines.append(f"| {r['level']} | {r['cutoff']} | {r['hits']} | {r['misses']} | {r['false_alerts']} | "
                     f"{r['correct_negatives']} | {f(r['pod'])} | {f(r['far'])} | "
                     f"{f(r['median_weeks_before_declaration'], 1)} |")
    fa = df[(df["declared_affected"] == "no") & df["first_watch"].notna()]
    if len(fa):
        lines += ["", "Districts that reached Watch but were not declared, by province: " + "; ".join(
            f"{p} {n}" for p, n in fa.groupby("province").size().items()) + "."]
    lines += ["", "Read with care: the replay uses Final CHIRPS data (methodology Section 4), and the "
              "declared list was drawn up after the season with impact data, so a district can be dry "
              "without being declared, or declared for impacts the rainfall indicators do not capture."]
    return "\n".join(lines) + "\n"


def main(argv=None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    P = config.PROCESSED
    lead_path, names_path = P / "replay_lead_times.csv", P / "district_cropland_summary.csv"
    for p in (lead_path, names_path):
        if not p.exists():
            log.error("no %s: run the pipeline up to python -m zdw.evaluate first", p.name)
            sys.exit(1)
    lead = pd.read_csv(lead_path, dtype=str, keep_default_na=False)
    names = pd.read_csv(names_path, dtype=str)[["district_id", "district_name", "province"]]
    df = by_district(lead, load_declared(), names)
    decl = date.fromisoformat(config.NATIONAL_DECLARATION)
    table = pd.DataFrame([contingency(df, l, c) for l in LEVELS for c in (decl, None)])
    df.to_csv(P / "validation_2023_24.csv", index=False)
    (P / "validation_summary.md").write_text(summary(df, table), encoding="utf-8")
    for _, r in table.iterrows():
        log.info("%-7s %-26s POD %.2f  FAR %.2f  (%d hits, %d misses, %d false alerts)", r["level"],
                 r["cutoff"], r["pod"], r["far"], r["hits"], r["misses"], r["false_alerts"])
    log.info("wrote validation_2023_24.csv and validation_summary.md")


if __name__ == "__main__":
    main()
