"""When and where the 2023-24 deficits emerged, and how they compare with impact reports by sector.

Objective: connect the 2023-24 drought to documented impacts (methodology Section 8).

Reads the operational indicators (1991-2020 base) for the 2023-24 season, October 2023
to April 2024, the Upper Zambezi catchment series and the checked impact reports, and
writes to data/processed/:

  deficit_districts_2023_24.csv   per district and series: when the deficit first showed
                                  (below P20, below P10), how many months it lasted, and
                                  the longest unbroken run
  deficit_provinces_2023_24.csv   per province, series and month: share of districts below P20
  impact_sectors_2023_24.csv      one row per report and sector: the report's area, its dates,
                                  and the deficit in that area before the report
  impact_sectors_2023_24.md       the written summary

"Visible" means the date the month's indicator could be issued: the 3rd of the following
month, as in the replay (Section 9). Crop and food-security reports are compared with the
cropland-weighted series; livestock, pasture and water reports with the whole-district
series (Section 7, "Levels and checks by sector"). Water reports are also compared with
the Upper Zambezi catchment above Kariba, because Kariba and hydropower reports depend on
rain far upstream, not on the district where they are published.

A report's area is the districts it names; failing that, every district of the provinces it
names; failing that (national or regional reports), all districts. Only reports a person has
checked count (coder not "Claude (draft)"), and only the impact list.

Usage:
  python -m zdw.impacts
"""

from __future__ import annotations

import argparse
import logging
from datetime import date

import pandas as pd

from . import config
from .reports import CROSSWALK, REPORTS, load_crosswalk, records, split_names

log = logging.getLogger(__name__)

SEASON = "2023-24"
MONTHS = ["2023-10", "2023-11", "2023-12", "2024-01", "2024-02", "2024-03", "2024-04"]
DRAFT = "Claude (draft)"
SECTORS = {
    "crops": ("impact_crops", "crop"),
    "food_security": ("impact_food_security", "crop"),
    "livestock": ("impact_livestock", "area"),
    "pasture": ("impact_pasture", "area"),
    "water": ("impact_water", "area"),
}
SECTOR_NAMES = {"crops": "Crops (maize)", "food_security": "Food security", "livestock": "Livestock",
                "pasture": "Pasture", "water": "Water"}
SERIES_NAMES = {"crop": "cropland rainfall", "area": "whole-district rainfall"}


def issue_date(period: str) -> date:
    """The alert date for a month's indicator: the 3rd of the following month."""
    p = pd.Period(period, freq="M") + 1
    return date(p.year, p.month, 3)


def season_rows(ind: pd.DataFrame) -> pd.DataFrame:
    s = ind[ind["period"].isin(MONTHS)].copy()
    for c in ("below_p20", "below_p10"):
        s[c] = s[c].astype(str).str.lower().eq("true")
    return s.sort_values(["district_id", "period"])


def longest_run(flags: list[bool]) -> int:
    best = run = 0
    for f in flags:
        run = run + 1 if f else 0
        best = max(best, run)
    return best


def district_deficits(ind: pd.DataFrame, districts: pd.DataFrame, series: str) -> pd.DataFrame:
    """Per district: first month below P20 and P10 (and when visible), months below P20, longest run."""
    rows = []
    for did, g in season_rows(ind).groupby("district_id"):
        p20 = g.loc[g["below_p20"], "period"]
        p10 = g.loc[g["below_p10"], "period"]
        rows.append({
            "district_id": did, "series": series,
            "first_p20_month": p20.iloc[0] if len(p20) else "",
            "first_p20_visible": issue_date(p20.iloc[0]).isoformat() if len(p20) else "",
            "first_p10_month": p10.iloc[0] if len(p10) else "",
            "first_p10_visible": issue_date(p10.iloc[0]).isoformat() if len(p10) else "",
            "months_below_p20": int(g["below_p20"].sum()),
            "longest_run_p20": longest_run(list(g["below_p20"])),
            "months_below_p10": int(g["below_p10"].sum()),
        })
    out = pd.DataFrame(rows)
    return districts[["district_id", "district_name", "province"]].merge(out, on="district_id", how="right")


def province_shares(ind: pd.DataFrame, districts: pd.DataFrame, series: str) -> pd.DataFrame:
    s = season_rows(ind).merge(districts[["district_id", "province"]], on="district_id")
    g = s.groupby(["province", "period"]).agg(districts=("district_id", "nunique"),
                                              below_p20=("below_p20", "sum"),
                                              below_p10=("below_p10", "sum")).reset_index()
    g["share_p20"] = (g["below_p20"] / g["districts"]).round(3)
    g["share_p10"] = (g["below_p10"] / g["districts"]).round(3)
    g.insert(0, "series", series)
    return g


def catchment_dates(cat: pd.DataFrame) -> dict:
    s = season_rows(cat.assign(district_id="catchment"))
    p20 = s.loc[s["below_p20"], "period"]
    p10 = s.loc[s["below_p10"], "period"]
    return {"catchment_first_p20_visible": issue_date(p20.iloc[0]).isoformat() if len(p20) else "",
            "catchment_first_p10_visible": issue_date(p10.iloc[0]).isoformat() if len(p10) else "",
            "catchment_months_below_p20": int(s["below_p20"].sum())}


def report_area(r: dict, districts: pd.DataFrame, crosswalk: dict[str, str]) -> tuple[list[str], str]:
    """District IDs a report covers, and a short label for its area."""
    names = [crosswalk.get(n, n) for n in split_names(r.get("districts_named"))]
    by_name = districts.set_index("district_name")["district_id"]
    ids = [by_name[n] for n in names if n in by_name.index]
    if ids:
        return ids, f"{len(ids)} named districts"
    provs = split_names(r.get("provinces_named"))
    if provs:
        ids = districts.loc[districts["province"].isin(provs), "district_id"].tolist()
        return ids, f"{len(provs)} named provinces ({len(ids)} districts)"
    return districts["district_id"].tolist(), f"{r.get('geographic_level') or 'national'}: all districts"


def report_date(r: dict) -> str:
    return r.get("document_date") or r.get("original_publication_date") or ""


def compare_reports(reports: pd.DataFrame, deficits: dict[str, pd.DataFrame], districts: pd.DataFrame,
                    crosswalk: dict[str, str], catchment: dict) -> pd.DataFrame:
    """One row per checked impact report and sector it reports."""
    rows = []
    for r in records(reports):
        if r["include"] != "yes" or r["list"] != "impact" or not r["coder"] or r["coder"] == DRAFT:
            continue
        ids, area = report_area(r, districts, crosswalk)
        published = report_date(r)
        for sector, (col, series) in SECTORS.items():
            if r.get(col) != "yes":
                continue
            d = deficits[series]
            d = d[d["district_id"].isin(ids)]
            seen = pd.to_datetime(d["first_p20_visible"].replace("", None))
            by_report = (seen <= pd.Timestamp(published)).sum() if published else 0
            median_seen = seen.median()
            row = {
                "report_id": r["report_id"], "sector": sector, "source_org": r["source_org"],
                "geographic_level": r["geographic_level"], "area": area, "area_districts": len(ids),
                "published": published, "reported_onset": r.get("reported_onset_date", ""),
                "period_start": r.get("period_start", ""), "period_end": r.get("period_end", ""),
                "series": series,
                "deficit_first_visible": seen.min().date().isoformat() if seen.notna().any() else "",
                "deficit_median_visible": median_seen.date().isoformat() if pd.notna(median_seen) else "",
                "share_below_p20_by_report": round(by_report / len(ids), 3) if len(ids) else None,
                "median_months_below_p20": float(d["months_below_p20"].median()) if len(d) else None,
                "weeks_deficit_before_report": (round((pd.Timestamp(published) - median_seen).days / 7, 1)
                                                if published and pd.notna(median_seen) else None),
            }
            if sector == "water":
                row.update(catchment)
                if published and catchment.get("catchment_first_p20_visible"):
                    row["weeks_catchment_before_report"] = round(
                        (pd.Timestamp(published) - pd.Timestamp(catchment["catchment_first_p20_visible"])).days / 7, 1)
            rows.append(row)
    return pd.DataFrame(rows)


def sector_summary(comp: pd.DataFrame) -> pd.DataFrame:
    out = []
    for sector in SECTORS:
        c = comp[comp["sector"] == sector]
        if c.empty:
            out.append({"sector": sector, "reports": 0})
            continue
        first = c.sort_values("published").iloc[0]
        onsets = c["reported_onset"].fillna("").astype(str)
        onsets = onsets[onsets.str.match(r"\d{4}-\d{2}-\d{2}")]
        sub = c[c["geographic_level"].isin(["province", "district"])]
        out.append({
            "sector": sector, "reports": c["report_id"].nunique(),
            "subnational_reports": sub["report_id"].nunique(),
            "first_report": first["published"], "first_report_id": first["report_id"],
            "earliest_stated_onset": onsets.min() if len(onsets) else "",
            "median_weeks_deficit_before_report": c["weeks_deficit_before_report"].median(),
            "weeks_before_first_report": first["weeks_deficit_before_report"],
        })
    return pd.DataFrame(out)


def fmt_month(p: str) -> str:
    return pd.Period(p, freq="M").strftime("%b %Y") if p else "never"


def summary_md(dd: dict[str, pd.DataFrame], prov: pd.DataFrame, comp: pd.DataFrame, summ: pd.DataFrame,
               catchment: dict, n_checked: int, n_drafts: int) -> str:
    crop = dd["crop"]
    L = ["# 2023-24 deficits and documented impacts, by sector", "",
         f"Produced by `python -m zdw.impacts`. Season {SEASON}, October to April, observed rainfall "
         "(1991-2020 base). \"Visible\" = the alert date for that month (3rd of the next month).", "",
         f"Reports used: the {n_checked} impact reports a person has checked. "
         + (f"{n_drafts} impact reports still marked `Claude (draft)` are left out." if n_drafts else
            "No impact reports are still drafts."), "",
         "## When and where the deficit emerged (cropland rainfall)", "",
         "Share of districts with the 3-month (Oct-Nov: season-to-date) total below the 20th percentile:", ""]
    p = prov[prov["series"] == "crop"].pivot(index="province", columns="period", values="share_p20")
    p = p.reindex(columns=MONTHS)
    L.append("| Province | " + " | ".join(fmt_month(m) for m in MONTHS) + " |")
    L.append("| --- |" + " --- |" * len(MONTHS))
    for prov_name, r in p.iterrows():
        L.append(f"| {prov_name} | " + " | ".join(f"{v:.0%}" for v in r) + " |")
    L += ["", "First month below P20, by province (median over districts; cropland rainfall), "
          "and how long it lasted:", "",
          "| Province | Districts | Ever below P20 | Median first month | Median months below P20 | "
          "Median longest run | Ever below P10 |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for prov_name, g in crop.groupby("province"):
        hit = g[g["first_p20_month"] != ""]
        first = sorted(hit["first_p20_month"])[len(hit) // 2] if len(hit) else ""
        L.append(f"| {prov_name} | {len(g)} | {len(hit)} | {fmt_month(first)} | "
                 f"{g['months_below_p20'].median():.0f} | {g['longest_run_p20'].median():.0f} | "
                 f"{(g['first_p10_month'] != '').sum()} |")
    L += ["", f"Upper Zambezi catchment above Kariba: below P20 visible from "
          f"{catchment.get('catchment_first_p20_visible') or 'never'}, below P10 from "
          f"{catchment.get('catchment_first_p10_visible') or 'never'}, "
          f"{catchment.get('catchment_months_below_p20', 0)} of 7 months below P20.", "",
          "## Deficit against the first report, by sector", "",
          "Weeks = report publication date minus the median date the deficit became visible in the "
          "report's area. Positive = the rainfall deficit showed first.", "",
          "| Sector | Series | Reports | Sub-national | First report | Earliest stated onset | "
          "Weeks before first report | Median weeks before reports |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for _, s in summ.iterrows():
        if not s.get("reports"):
            L.append(f"| {SECTOR_NAMES[s['sector']]} | {SERIES_NAMES[SECTORS[s['sector']][1]]} | 0 | | | | | |")
            continue
        L.append(f"| {SECTOR_NAMES[s['sector']]} | {SERIES_NAMES[SECTORS[s['sector']][1]]} | {s['reports']} | "
                 f"{s['subnational_reports']} | {s['first_report']} ({s['first_report_id']}) | "
                 f"{s['earliest_stated_onset'] or '-'} | {s['weeks_before_first_report']:.1f} | "
                 f"{s['median_weeks_deficit_before_report']:.1f} |")
    w = comp[comp["sector"] == "water"]
    if len(w) and "weeks_catchment_before_report" in w:
        L += ["", f"Water reports against the catchment: the catchment deficit was visible a median of "
              f"{w['weeks_catchment_before_report'].median():.1f} weeks before the water reports."]
    L += ["", "## Each report", "",
          "| Report | Sector | Level | Area | Published | Deficit visible (median) | Share of area below P20 "
          "by then | Weeks |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for _, r in comp.sort_values(["sector", "published"]).iterrows():
        L.append(f"| {r['report_id']} {r['source_org']} | {SECTOR_NAMES[r['sector']]} | {r['geographic_level']} | "
                 f"{r['area']} | {r['published']} | {r['deficit_median_visible'] or '-'} | "
                 f"{r['share_below_p20_by_report']:.0%} | {r['weeks_deficit_before_report']} |")
    L += ["", "## Limits", "",
          "- Report dates are publication dates: impacts were usually happening before they were "
          "written up, so the weeks above are an upper bound on how far the rainfall led the impacts.",
          "- National and regional reports are compared with all 116 districts; only district- and "
          "province-level reports locate an impact.",
          "- Livestock and pasture are thinly reported; read their rows as examples, not estimates.", ""]
    return "\n".join(L)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    P = config.PROCESSED
    districts = pd.read_csv(P / "district_cropland_summary.csv", dtype={"district_id": str})
    series = {"crop": pd.read_csv(P / "indicators_monthly.csv", dtype={"district_id": str, "period": str}),
              "area": pd.read_csv(P / "indicators_monthly_area.csv", dtype={"district_id": str, "period": str})}
    dd = {k: district_deficits(v, districts, k) for k, v in series.items()}
    prov = pd.concat([province_shares(v, districts, k) for k, v in series.items()], ignore_index=True)
    cpath = P / "catchment_monthly.csv"
    catchment = catchment_dates(pd.read_csv(cpath, dtype={"period": str})) if cpath.exists() else {}
    if not catchment:
        log.warning("no catchment_monthly.csv: run python -m zdw.catchment series first")
    reports = pd.read_csv(REPORTS, dtype=str, keep_default_na=False)
    comp = compare_reports(reports, dd, districts, load_crosswalk(CROSSWALK), catchment)
    summ = sector_summary(comp)
    imp = reports[(reports["include"] == "yes") & (reports["list"] == "impact")]
    n_drafts = int((imp["coder"] == DRAFT).sum())
    pd.concat(dd.values(), ignore_index=True).to_csv(P / "deficit_districts_2023_24.csv", index=False)
    prov.to_csv(P / "deficit_provinces_2023_24.csv", index=False)
    comp.to_csv(P / "impact_sectors_2023_24.csv", index=False)
    md = summary_md(dd, prov, comp, summ, catchment, len(imp) - n_drafts, n_drafts)
    (P / "impact_sectors_2023_24.md").write_text(md, encoding="utf-8")
    log.info("%d report-sector rows from %d checked impact reports; summary in impact_sectors_2023_24.md",
             len(comp), comp["report_id"].nunique() if len(comp) else 0)


if __name__ == "__main__":
    main()
