"""Follow one district through the 2023-24 season (work plan step 6: the case-study demo).

Writes data/processed/demo_<district>.md: the monthly alerts the district would have received
from October 2023 to April 2024 (level, what triggered it, the observed total against P20 and
P10), the field checks each level calls for, when the deficit showed in the whole-district
series used for pasture and water, whether the district was declared, and the checked reports
that name it or its province, with how far the deficit led each one.

Run zdw.evaluate and zdw.impacts first.

Usage:
  python -m zdw.demo --district Kalabo
"""

from __future__ import annotations

import argparse
import logging

import pandas as pd

from . import config
from .reports import REPORTS, split_names

log = logging.getLogger(__name__)

CHECKS = config.ROOT / "dbt" / "seeds" / "alert_level_checks.csv"
SECTOR_NAMES = {"crops": "crops", "food_security": "food security", "livestock": "livestock",
                "pasture": "pasture", "water": "water"}


def fmt_mm(v) -> str:
    return "" if pd.isna(v) else f"{v:.0f}"


def monthly_rows(replay: pd.DataFrame, checks: pd.DataFrame) -> list[str]:
    c = checks.set_index("level")
    out = ["| Alert date | Level | Observed total (mm) | P20 / P10 (mm) | Months below P20 | Dec-Feb dry spell (days) "
           "| Triggers | Crop checks | Pasture checks | Water checks |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for _, r in replay.iterrows():
        lvl = r["level"] if isinstance(r["level"], str) and r["level"] else "None"
        spell = "" if pd.isna(r["dry_spell_decfeb_days"]) else f"{r['dry_spell_decfeb_days']:.0f}"
        dur = "" if pd.isna(r["deficit_duration_months"]) else f"{r['deficit_duration_months']:.0f}"
        limits = "" if pd.isna(r["p20_mm"]) else f"{fmt_mm(r['p20_mm'])} / {fmt_mm(r['p10_mm'])}"
        trig = r["triggers"] if isinstance(r["triggers"], str) else ""
        if not limits:
            trig = trig or "no indicator: Aug-Oct is dry season (Section 3)"
        out.append(f"| {r['issue_date']} | **{lvl}** | {fmt_mm(r['obs_total_mm'])} | {limits} | {dur} | {spell} | "
                   f"{trig} | {c.at[lvl, 'crop_checks']} | {c.at[lvl, 'pasture_checks']} | {c.at[lvl, 'water_checks']} |")
    return out


def first_dates(replay: pd.DataFrame) -> dict[str, str]:
    rank = {"Watch": 1, "Warning": 2, "Alert": 3}
    r = replay.assign(rank=replay["level"].map(rank).fillna(0))
    return {lvl: (r.loc[r["rank"] >= n, "issue_date"].min() if (r["rank"] >= n).any() else "")
            for lvl, n in rank.items()}


def reports_for(name: str, province: str, reports: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in reports.iterrows():
        if r["include"] != "yes" or r["coder"] in ("", "Claude (draft)"):
            continue
        if name.lower() in [x.lower() for x in split_names(r["districts_named"])]:
            how = "district"
        elif province in split_names(r["provinces_named"]):
            how = "province"
        else:
            continue
        rows.append({**r.to_dict(), "named_as": how})
    return pd.DataFrame(rows)


def build(name: str) -> str:
    P = config.PROCESSED
    replay = pd.read_csv(P / "replay_2023_24.csv", keep_default_na=False, na_values=[""])
    replay = replay[replay["district_name"].str.lower() == name.lower()].sort_values("issue_date")
    if replay.empty:
        raise SystemExit(f"no district called {name!r} in replay_2023_24.csv")
    name = replay["district_name"].iloc[0]
    province = replay["province"].iloc[0]
    did = replay["district_id"].iloc[0]
    checks = pd.read_csv(CHECKS, keep_default_na=False)
    reports = pd.read_csv(REPORTS, dtype=str, keep_default_na=False)
    named = reports_for(name, province, reports)
    first = first_dates(replay)
    decl = pd.Timestamp(config.NATIONAL_DECLARATION)
    declared = config.REFERENCE / "declared_districts_2024.csv"
    dec = ""
    if declared.exists():
        d = pd.read_csv(declared, dtype=str, keep_default_na=False)
        d = d[d["district_name"] == name]
        if len(d):
            dec = ("declared drought-affected" if d["declared_affected"].iloc[0] == "yes" else "not declared")
            if d["people_in_need_class"].iloc[0]:
                dec += f" (people in need: {d['people_in_need_class'].iloc[0]})"
    area = pd.DataFrame()
    if (P / "deficit_districts_2023_24.csv").exists():
        dd = pd.read_csv(P / "deficit_districts_2023_24.csv", dtype={"district_id": str}, keep_default_na=False)
        area = dd[(dd["district_id"] == did)].set_index("series")

    def weeks(d: str) -> str:
        return f"{(decl - pd.Timestamp(d)).days / 7:.1f}" if d else "-"

    L = [f"# Demo: {name} district ({province} Province) through the 2023-24 season", "",
         f"Produced by `python -m zdw.demo --district {name}`. Alerts as the dashboard would have issued them on the "
         "3rd of each month, from observed rainfall only (methodology Section 7), with the checks each level calls "
         "for. The replay uses CHIRPS Final data in place of the Preliminary data an operational run would use "
         "(Section 4).", "",
         "## Summary", "",
         f"- **First levels:** Watch {first['Watch'] or 'never'}, Warning {first['Warning'] or 'never'}, "
         f"Alert {first['Alert'] or 'never'}; that is {weeks(first['Watch'])}, {weeks(first['Warning'])} and "
         f"{weeks(first['Alert'])} weeks before the national declaration on {config.NATIONAL_DECLARATION}.",
         f"- **Declaration list:** {dec or 'not in the list'}."]
    if len(area):
        for s, label in (("crop", "cropland rainfall (crops)"), ("area", "whole-district rainfall (pasture, water)")):
            if s in area.index:
                a = area.loc[s]
                L.append(f"- **Deficit, {label}:** below P20 from {a['first_p20_month'] or 'never'} "
                         f"(visible {a['first_p20_visible'] or '-'}), below P10 from {a['first_p10_month'] or 'never'}; "
                         f"{a['months_below_p20']} of 7 months below P20, longest run {a['longest_run_p20']}.")
    if len(named):
        d = named[named["named_as"] == "district"]
        L.append(f"- **Reports:** {len(named)} checked reports name {name} or {province} Province; "
                 f"{len(d)} name {name} itself" + (f" (first: {d.sort_values('original_publication_date').iloc[0]['report_id']})"
                                                   if len(d) else "") + ".")
    L += ["", "## Month by month", ""] + monthly_rows(replay, checks)
    if len(named):
        L += ["", f"## Reports naming {name} or {province} Province", "",
              f"Weeks = report published minus {name}'s first alert ({first['Watch'] or '-'}); positive = the alert "
              "came first.", "",
              f"| Report | Published | Names | Sectors | Weeks after {name}'s first alert | Key facts (our coding) |",
              "| --- | --- | --- | --- | --- | --- |"]
        for _, r in named.sort_values("original_publication_date").iterrows():
            sec = [SECTOR_NAMES[k] for k in SECTOR_NAMES if r.get(f"impact_{k}") == "yes"]
            pub = r["document_date"] or r["original_publication_date"]
            lead = (f"{(pd.Timestamp(pub) - pd.Timestamp(first['Watch'])).days / 7:.1f}"
                    if pub and first["Watch"] else "")
            L.append(f"| {r['report_id']} {r['source_org']} ({r['list'].replace('_', ' ')}) | "
                     f"{pub} | {r['named_as']} | "
                     f"{', '.join(sec) or '-'} | {lead or '-'} | {r['key_facts']} |")
    L += ["", "## How to show it on the dashboard", "",
          f"1. **Field follow-up** dashboard, Alert map: set the month filter to each alert date in turn and select "
          f"{name}; the District history sheet shows its rainfall against P20 and P10.",
          "2. The 2023-24 follow-up list shows its level, triggers and the crop, pasture and water checks.",
          "3. The **2023-24 timeline** sheet shows the same months against the early warnings, the impact "
          "reports by sector and the declaration.", ""]
    return "\n".join(L)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--district", default="Kalabo")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    md = build(a.district)
    out = config.PROCESSED / f"demo_{a.district.lower().replace(' ', '_')}.md"
    out.write_text(md, encoding="utf-8")
    log.info("wrote %s", out)


if __name__ == "__main__":
    main()
