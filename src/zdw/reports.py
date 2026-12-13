"""Check the hand-built impact report list (methodology Section 8).

The list is data/reference/impact_reports.csv; the coding rules are in
docs/report_coding.md.

Usage:
  python -m zdw.reports           # same as: python -m zdw.reports check
  python -m zdw.reports check     # errors exit with status 1; warnings do not
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from . import config

log = logging.getLogger(__name__)
REPORTS = config.REFERENCE / "impact_reports.csv"
CROSSWALK = config.REFERENCE / "district_name_crosswalk.csv"

COLUMNS = [
    "report_id", "list", "include", "exclude_reason", "url", "title", "source_org", "content_format",
    "document_date", "original_publication_date", "reliefweb_posted_date", "geographic_level",
    "provinces_named", "districts_named", "impact_crops", "impact_livestock", "impact_pasture",
    "impact_water", "impact_food_security", "period_start", "period_end", "date_type",
    "reported_onset_date", "key_facts", "coder", "coded_on",
]
IMPACTS = ["impact_crops", "impact_livestock", "impact_pasture", "impact_water", "impact_food_security"]
DATES = ["document_date", "original_publication_date", "reliefweb_posted_date", "period_start",
         "period_end", "reported_onset_date", "coded_on"]
ALLOWED = {
    "list": {"impact", "early_warning"},
    "include": {"yes", "no", "maybe"},
    "content_format": {"Analysis", "Appeal", "Assessment", "News and Press Release", "Situation Report", "Other"},
    "geographic_level": {"regional", "national", "province", "district"},
    "date_type": {"publication", "onset"},
    **{c: {"yes", "no"} for c in IMPACTS},
}
PROVINCES = {"Central", "Copperbelt", "Eastern", "Luapula", "Lusaka", "Muchinga", "North-Western",
             "Northern", "Southern", "Western"}
CODING = ["geographic_level", "date_type", "coder", "coded_on"]
MAX_KEY_FACTS = 300  # characters: notes, not passages copied from the report


def split_names(value) -> list[str]:
    return [x.strip() for x in str(value).split(";") if x.strip()] if isinstance(value, str) else []


def blank(v) -> bool:
    return v is None or (isinstance(v, float) and v != v) or (isinstance(v, str) and not v.strip())


def records(df: pd.DataFrame) -> list[dict]:
    """Rows as plain dicts: empty cells become None and text is trimmed.

    Plain dicts, because pandas turns an all-empty column back into NaN.
    """
    return [{k: (None if blank(v) else (v.strip() if isinstance(v, str) else v)) for k, v in r.items()}
            for r in df.astype(object).to_dict("records")]


def official_districts(processed: Path = config.PROCESSED) -> set[str] | None:
    p = processed / "district_cropland_summary.csv"
    return set(pd.read_csv(p)["district_name"]) if p.exists() else None


def load_crosswalk(path: Path = CROSSWALK) -> dict[str, str]:
    if not path.exists():
        return {}
    c = pd.read_csv(path, dtype=str).fillna("")
    return {a.strip().lower(): d.strip() for a, d in zip(c["alias"], c["district_name"]) if a.strip()}


def parse_date(v) -> date | None:
    return date.fromisoformat(v) if isinstance(v, str) and v.strip() else None


def check(df: pd.DataFrame, districts: set[str] | None = None,
          crosswalk: dict[str, str] | None = None) -> tuple[list[str], list[str]]:
    """Return (errors, warnings) for the report list."""
    errors, warnings = [], []
    crosswalk = crosswalk or {}
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        return [f"missing columns: {', '.join(missing)}"], []
    extra = [c for c in df.columns if c not in COLUMNS]
    if extra:
        warnings.append(f"extra columns (ignored): {', '.join(extra)}")
    rows = records(df)

    for c in ("report_id", "url"):
        seen, dup = set(), []
        for r in rows:
            v = r[c]
            if v is not None and v in seen and v not in dup:
                dup.append(v)
            seen.add(v)
        if dup:
            errors.append(f"duplicate {c}: {', '.join(map(str, dup))}")

    lower_districts = {d.lower(): d for d in districts} if districts else {}
    for i, r in enumerate(rows):
        rid = r["report_id"] or f"row {i + 2}"
        err = lambda m: errors.append(f"{rid}: {m}")  # noqa: E731
        warn = lambda m: warnings.append(f"{rid}: {m}")  # noqa: E731

        if not r["report_id"] or not re.fullmatch(r"R\d{3,}", str(r["report_id"])):
            err("report_id must look like R001")
        for c in ("list", "include", "url", "title", "source_org", "original_publication_date"):
            if not r[c]:
                err(f"{c} is required")
        if r["url"] and not str(r["url"]).startswith(("http://", "https://")):
            err("url must start with http:// or https://")
        for c, allowed in ALLOWED.items():
            if r[c] and r[c] not in allowed:
                err(f"{c} = {r[c]!r}; allowed: {', '.join(sorted(allowed))}")
        dates = {}
        for c in DATES:
            try:
                dates[c] = parse_date(r[c])
            except ValueError:
                err(f"{c} = {r[c]!r} is not a YYYY-MM-DD date")
        if r["include"] == "no" and not r["exclude_reason"]:
            err("exclude_reason is required when include is no")

        p = dates.get("original_publication_date")
        d = dates.get("document_date")
        if p and d and d > p:
            err("document_date is after original_publication_date")
        if dates.get("reliefweb_posted_date") and p and dates["reliefweb_posted_date"] < p:
            warn("reliefweb_posted_date is before original_publication_date")
        s, e = dates.get("period_start"), dates.get("period_end")
        if s and e and s > e:
            err("period_start is after period_end")
        if r["date_type"] == "onset" and not dates.get("reported_onset_date"):
            err("reported_onset_date is required when date_type is onset")
        if r["date_type"] == "publication" and dates.get("reported_onset_date"):
            warn("reported_onset_date is filled but date_type is publication")
        if r["key_facts"] and len(str(r["key_facts"])) > MAX_KEY_FACTS:
            warn(f"key_facts is longer than {MAX_KEY_FACTS} characters: keep notes short, in your own words")

        provinces = split_names(r["provinces_named"])
        bad = [x for x in provinces if x not in PROVINCES]
        if bad:
            err(f"unknown province(s): {', '.join(bad)}")
        names = split_names(r["districts_named"])
        if districts:
            unknown = [x for x in names if x.lower() not in lower_districts and x.lower() not in crosswalk]
            if unknown:
                err(f"unknown district(s): {', '.join(unknown)} (fix the spelling or add a crosswalk row)")
        level = r["geographic_level"]
        if level in ("regional", "national") and names:
            warn(f"districts are named but geographic_level is {level}")
        if level == "district" and not names:
            err("geographic_level is district but no districts are named")
        if level == "province" and not provinces:
            err("geographic_level is province but no provinces are named")

        if r["include"] == "yes":
            uncoded = [c for c in CODING if not r[c]]
            if uncoded:
                warn(f"not coded yet ({', '.join(uncoded)} empty)")
            elif r["list"] == "impact" and not any(r[c] for c in IMPACTS):
                warn("no impact column filled: enter yes or no for the impacts the report discusses")
    return errors, warnings


def resolve_districts(df: pd.DataFrame, crosswalk: dict[str, str], districts: set[str]) -> pd.DataFrame:
    """One row per (report, official district name) for coded, included reports."""
    lower = {d.lower(): d for d in districts}
    rows = []
    for rid, names in zip(df["report_id"], df["districts_named"]):
        for n in split_names(names):
            rows.append((rid, crosswalk.get(n.lower(), lower.get(n.lower(), n))))
    return pd.DataFrame(rows, columns=["report_id", "district_name"])


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", default="check", choices=["check"],
                    help="check (the default): validate impact_reports.csv")
    ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    df = pd.read_csv(REPORTS, dtype=str, keep_default_na=False)
    districts = official_districts()
    if districts is None:
        log.warning("no district_cropland_summary.csv yet: district names are not checked")
    errors, warnings = check(df, districts, load_crosswalk())
    inc = [r for r in records(df) if r["include"] == "yes"]
    log.info("%d reports listed: %d included (%d impact, %d early warning), %d coded",
             len(df), len(inc), sum(r["list"] == "impact" for r in inc),
             sum(r["list"] == "early_warning" for r in inc),
             sum(all(r[c] for c in CODING) for r in inc))
    for w in warnings:
        log.warning(w)
    for e in errors:
        log.error(e)
    if errors:
        log.error("%d error(s): see docs/report_coding.md", len(errors))
        sys.exit(1)
    log.info("no errors")


if __name__ == "__main__":
    main()
