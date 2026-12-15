"""Impact timeline and report lead times for 2023-24 (methodology Sections 8 and 9).

Reads the coded report list (data/reference/impact_reports.csv) and the replay
lead times from zdw.evaluate (data/processed/replay_lead_times.csv), and writes:

  report_timeline.csv         one row per included report, with the date that counts
  report_lead_times.csv       per district: first report naming it or its province,
                              first Watch / Warning / Alert, and the lead time in weeks
  report_timeline_summary.md  the national picture and the district lead times

Lead time = date of the first report naming the district (or its province) minus
the date of the first alert. Positive means the alert came first. Regional and
national reports are never spread to districts (docs/report_coding.md, Rules);
they appear only in the national timeline.

Rows still marked coder = "Claude (draft)" have not been checked by a person and
are left out unless --include-drafts is given, which marks every output as
provisional.

Usage:
  python -m zdw.timeline
  python -m zdw.timeline --include-drafts
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import date

import numpy as np
import pandas as pd

from . import config
from .reports import IMPACTS, REPORTS, records, split_names

log = logging.getLogger(__name__)
DRAFT = "Claude (draft)"
LEVELS = ["watch", "warning", "alert"]
LEVEL_NAMES = {"watch": "Watch", "warning": "Warning", "alert": "Alert"}
NOT_NAMED = "not name zambia"  # matches "does not" and "do not name Zambia"


def event_date(r: dict) -> tuple[str | None, str]:
    """The date that counts for lead time, and which column it came from."""
    if r.get("date_type") == "onset" and r.get("reported_onset_date"):
        return r["reported_onset_date"], "reported onset"
    if r.get("document_date"):
        return r["document_date"], "document date"
    return r.get("original_publication_date"), "original publication"


def build_timeline(df: pd.DataFrame, include_drafts: bool = False) -> pd.DataFrame:
    """Included, coded reports with the date that counts, oldest first."""
    decl = date.fromisoformat(config.NATIONAL_DECLARATION)
    rows = []
    for r in records(df):
        if r["include"] != "yes" or not r["geographic_level"] or not r["coder"]:
            continue
        draft = r["coder"] == DRAFT
        if draft and not include_drafts:
            continue
        d, basis = event_date(r)
        if not d:
            continue
        facts = (r["key_facts"] or "")
        rows.append({
            "report_id": r["report_id"], "list": r["list"], "event_date": d, "date_basis": basis,
            "weeks_before_declaration": round((decl - date.fromisoformat(d)).days / 7, 1),
            "published_date": r["document_date"] or r["original_publication_date"],
            "geographic_level": r["geographic_level"], "provinces_named": r["provinces_named"] or "",
            "districts_named": r["districts_named"] or "",
            "names_zambia": NOT_NAMED not in facts.lower(),
            "source_org": r["source_org"], "title": r["title"], "url": r["url"],
            **{c: r[c] or "" for c in IMPACTS}, "key_facts": facts, "draft": draft,
        })
    cols = ["report_id", "list", "event_date", "date_basis", "weeks_before_declaration", "published_date",
            "geographic_level", "provinces_named", "districts_named", "names_zambia",
            "source_org", "title", "url", *IMPACTS, "key_facts", "draft"]
    return pd.DataFrame(rows, columns=cols).sort_values(["event_date", "report_id"], ignore_index=True)


def district_lead_times(timeline: pd.DataFrame, lead: pd.DataFrame) -> pd.DataFrame:
    """First impact report naming each district or its province, against the first alerts."""
    imp = timeline[timeline["list"] == "impact"]
    out = []
    for _, d in lead.iterrows():
        hits, published = [], []
        for _, r in imp.iterrows():
            districts = [x.lower() for x in split_names(r["districts_named"])]
            how = ("district" if str(d["district_name"]).lower() in districts
                   else "province" if d["province"] in split_names(r["provinces_named"]) else None)
            if how:
                hits.append((r["event_date"], r["report_id"], how))
                published.append(r["published_date"])
        row = {"district_id": d["district_id"], "province": d["province"], "district_name": d["district_name"]}
        if hits:
            first = min(hits)
            row.update(first_report_date=first[0], first_report_id=first[1], named_as=first[2],
                       reports_naming=len(hits))
        else:
            row.update(first_report_date=None, first_report_id=None, named_as=None, reports_naming=0)
        row["first_published_date"] = min(published) if published else None
        for lvl in LEVELS:
            a = d.get(f"first_{lvl}")
            a = None if (a is None or (isinstance(a, float) and np.isnan(a)) or a == "") else str(a)
            row[f"first_{lvl}"] = a
            if a and row["first_report_date"]:
                days = (date.fromisoformat(row["first_report_date"]) - date.fromisoformat(a)).days
                row[f"{lvl}_lead_weeks"] = round(days / 7, 1)
            else:
                row[f"{lvl}_lead_weeks"] = np.nan
            if a and row["first_published_date"]:
                days = (date.fromisoformat(row["first_published_date"]) - date.fromisoformat(a)).days
                row[f"{lvl}_lead_weeks_published"] = round(days / 7, 1)
            else:
                row[f"{lvl}_lead_weeks_published"] = np.nan
        out.append(row)
    return pd.DataFrame(out)


def first(t: pd.DataFrame, mask) -> pd.Series | None:
    s = t[mask]
    return s.iloc[0] if len(s) else None


def summary(timeline: pd.DataFrame, dl: pd.DataFrame, include_drafts: bool) -> str:
    decl = config.NATIONAL_DECLARATION
    lines = ["# 2023-24 impact timeline and report lead times", ""]
    if include_drafts:
        lines += ["**Provisional:** this run includes rows marked `Claude (draft)` that a person has not "
                  "checked yet. Do not quote these numbers until every row is checked.", ""]
    n_draft = int(timeline["draft"].sum())
    lines += [f"Reports used: {len(timeline)} ({(timeline['list'] == 'impact').sum()} impact, "
              f"{(timeline['list'] == 'early_warning').sum()} early warning; {n_draft} still drafts). "
              f"National declaration: {decl}.", "", "## National timeline", "",
              "| Milestone | Date | Weeks before declaration | Report |", "| --- | --- | --- | --- |"]
    ew = timeline["list"] == "early_warning"
    milestones = [
        ("First early warning (any)", first(timeline, ew)),
        ("First early warning naming Zambia", first(timeline, ew & timeline["names_zambia"])),
        ("First reported onset of the dry spell", first(timeline, timeline["date_basis"] == "reported onset")),
        ("First impact report", first(timeline, timeline["list"] == "impact")),
        ("First impact report naming a province or district",
         first(timeline, (timeline["list"] == "impact") & timeline["geographic_level"].isin(["province", "district"]))),
    ]
    for name, r in milestones:
        if r is None:
            lines.append(f"| {name} | none | | |")
        else:
            lines.append(f"| {name} | {r['event_date']} ({r['date_basis']}) | {r['weeks_before_declaration']} "
                         f"| {r['report_id']} {r['source_org']} |")
    for lvl in LEVELS:
        w = dl[f"first_{lvl}"].dropna()
        if len(w):
            lines.append(f"| First rainfall {LEVEL_NAMES[lvl]} (any district) | {min(w)} | "
                         f"{round((date.fromisoformat(decl) - date.fromisoformat(min(w))).days / 7, 1)} | replay |")
    named = dl[dl["first_report_date"].notna()]
    lines += ["", "## District lead times", "",
              f"{len(named)} of {len(dl)} districts are named in an impact report, directly or through their "
              "province. Lead time = first report date minus first alert date, in weeks; positive means the "
              "alert came first.", "",
              "Two report dates are compared: the date that counts under the codebook rule (a reported "
              "onset where the report gives one, otherwise the publication date) and the date the first "
              "report was published, which is when the information was actually available.", ""]
    for suffix, label in (("", "Codebook date (onset where reported)"), ("_published", "Publication date")):
        lines += [f"**{label}**", "",
                  "| Alert level | Districts with both dates | Alert first | Median lead (weeks) | Range |",
                  "| --- | --- | --- | --- | --- |"]
        for lvl in LEVELS:
            x = named[f"{lvl}_lead_weeks{suffix}"].dropna()
            if len(x):
                lines.append(f"| {LEVEL_NAMES[lvl]} | {len(x)} | {(x > 0).sum()} | {x.median():.1f} "
                             f"| {x.min():.1f} to {x.max():.1f} |")
            else:
                lines.append(f"| {LEVEL_NAMES[lvl]} | 0 | | | |")
        lines.append("")
    by = (named.groupby("province")
          .agg(districts=("district_id", "size"), first_report=("first_report_date", "min"),
               first_published=("first_published_date", "min"),
               lead=("watch_lead_weeks", "median"),
               lead_pub=("watch_lead_weeks_published", "median"))
          .reset_index())
    if len(by):
        lines += ["**By province, Watch**", "",
                  "| Province | Districts | Codebook date | Median lead, weeks | First published | Median lead, weeks |",
                  "| --- | --- | --- | --- | --- | --- |"]
        f = lambda v: "" if pd.isna(v) else f"{v:.1f}"  # noqa: E731
        for _, r in by.iterrows():
            lines.append(f"| {r['province']} | {r['districts']} | {r['first_report']} | {f(r['lead'])} "
                         f"| {r['first_published']} | {f(r['lead_pub'])} |")
    named = {x.lower() for v in timeline.loc[timeline["list"] == "impact", "districts_named"]
             for x in split_names(v)}
    n_named = int(dl["district_name"].astype(str).str.lower().isin(named).sum()) if len(dl) else 0
    where = (f"{n_named} districts are named directly in a report; the first report for every district "
             "still comes from a province mention, because province-level reports came first"
             if n_named else "No report names districts yet, so district lead times rest on province mentions")
    lines += ["", "Notes: most reports give only a publication date, so report dates lag the impacts "
              f"they describe. {where}. Alert levels come from observed rainfall only (methodology Section 7)."]
    return "\n".join(lines) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--include-drafts", action="store_true",
                    help="also use rows still marked 'Claude (draft)' (outputs are marked provisional)")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    lead_path = config.PROCESSED / "replay_lead_times.csv"
    if not lead_path.exists():
        log.error("no %s: run python -m zdw.evaluate first", lead_path.name)
        sys.exit(1)
    df = pd.read_csv(REPORTS, dtype=str, keep_default_na=False)
    lead = pd.read_csv(lead_path, dtype=str, keep_default_na=False)
    t = build_timeline(df, a.include_drafts)
    n_draft = sum(r["include"] == "yes" and r["coder"] == DRAFT for r in records(df))
    if t.empty:
        log.error("no checked reports to use (%d still marked %r): check them, or run with --include-drafts",
                  n_draft, DRAFT)
        sys.exit(1)
    if n_draft and not a.include_drafts:
        log.warning("%d included reports are still drafts and were left out", n_draft)
    dl = district_lead_times(t, lead)
    P = config.PROCESSED
    t.to_csv(P / "report_timeline.csv", index=False)
    dl.to_csv(P / "report_lead_times.csv", index=False)
    (P / "report_timeline_summary.md").write_text(summary(t, dl, a.include_drafts), encoding="utf-8")
    log.info("wrote report_timeline.csv, report_lead_times.csv and report_timeline_summary.md%s",
             " (provisional: includes drafts)" if a.include_drafts else "")


if __name__ == "__main__":
    main()
