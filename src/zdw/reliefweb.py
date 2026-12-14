"""ReliefWeb API: run the two saved searches and fetch report text for coding.

Needs an approved appname in .env (RELIEFWEB_APPNAME). ReliefWeb allows 1000 calls
a day and 1000 results a call; this module makes one call per search and one per
report fetched, with a pause between calls.

  python -m zdw.reliefweb search        # both searches -> data/raw/reliefweb/search_*.csv,
                                        # compared with data/reference/impact_reports.csv
  python -m zdw.reliefweb search --add  # also add new results as rows with include = maybe
  python -m zdw.reliefweb fetch         # report text of every yes/maybe row
                                        # -> data/raw/reliefweb/reports/<report_id>.md
  python -m zdw.reliefweb fetch R001 R097 --pdf   # chosen rows, with their PDF attachments

Report text and PDFs stay in data/raw/ on your computer and are never committed:
ReliefWeb's terms allow copying for personal, non-commercial use, not redistributing
or compiling the material (docs/report_coding.md).
"""

from __future__ import annotations

import argparse
import html
import logging
import os
import re
import sys
import time
from dataclasses import dataclass

import pandas as pd
import requests

from . import config
from .reports import COLUMNS, REPORTS, check, records

log = logging.getLogger(__name__)
API = "https://api.reliefweb.int/v2"
OUT = config.DATA / "raw" / "reliefweb"
PAUSE_S = 1.0
ZAMBIA, DROUGHT, ENGLISH = 256, 4672, 267
# Analysis, Appeal, Assessment, News and Press Release, Situation Report
FORMATS = [3, 4, 5, 8, 10]
FORMAT_NAMES = {"Analysis", "Appeal", "Assessment", "News and Press Release", "Situation Report"}


@dataclass(frozen=True)
class Search:
    """One of the two saved searches in docs/report_coding.md."""
    list: str
    primary_country_only: bool
    date_from: str
    date_to: str

    def body(self) -> dict:
        cond = [
            {"field": "country.id", "value": ZAMBIA},
            {"field": "disaster_type.id", "value": DROUGHT},
            {"field": "language.id", "value": ENGLISH},
            {"field": "format.id", "value": FORMATS, "operator": "OR"},
            {"field": "date.original",
             "value": {"from": f"{self.date_from}T00:00:00+00:00", "to": f"{self.date_to}T23:59:59+00:00"}},
        ]
        if self.primary_country_only:
            cond.insert(0, {"field": "primary_country.id", "value": ZAMBIA})
        return {
            "limit": 1000,
            "sort": ["date.original:desc"],
            "fields": {"include": ["title", "url_alias", "date.original", "date.created",
                                   "source.shortname", "format.name", "primary_country.name"]},
            "filter": {"operator": "AND", "conditions": cond},
        }


SEARCHES = [
    Search("impact", True, "2023-10-01", "2024-06-30"),
    Search("early_warning", False, "2023-10-01", "2024-02-29"),
]


def appname() -> str:
    try:
        from dotenv import load_dotenv
        load_dotenv(config.ROOT / ".env")
    except ImportError:
        pass
    name = os.environ.get("RELIEFWEB_APPNAME", "").strip()
    if not name:
        raise SystemExit("RELIEFWEB_APPNAME is empty: add your approved appname to .env")
    return name


class Client:
    def __init__(self, name: str, session: requests.Session | None = None):
        self.name = name
        self.s = session or requests.Session()
        self.s.headers["User-Agent"] = f"zambia-drought-watch ({name})"
        self.calls = 0
        self._last = 0.0

    def _wait(self):
        dt = time.monotonic() - self._last
        if self._last and dt < PAUSE_S:
            time.sleep(PAUSE_S - dt)
        self._last = time.monotonic()
        self.calls += 1

    def post(self, path: str, body: dict) -> dict:
        self._wait()
        r = self.s.post(f"{API}/{path}", params={"appname": self.name}, json=body, timeout=60)
        return self._json(r)

    def get(self, path: str, params: dict) -> dict:
        self._wait()
        r = self.s.get(f"{API}/{path}", params={"appname": self.name, **params}, timeout=60)
        return self._json(r)

    @staticmethod
    def _json(r: requests.Response) -> dict:
        if r.status_code != 200:
            try:
                msg = r.json().get("error", {}).get("message", r.text[:200])
            except ValueError:
                msg = r.text[:200]
            raise SystemExit(f"ReliefWeb API error {r.status_code}: {msg}")
        return r.json()


def flatten(item: dict) -> dict:
    f = item.get("fields", {})
    d = f.get("date", {})
    return {
        "api_id": str(item.get("id", "")),
        "url": f.get("url_alias", ""),
        "title": f.get("title", ""),
        "source_org": "; ".join(s.get("shortname", "") for s in f.get("source", [])),
        "content_format": "; ".join(x.get("name", "") for x in f.get("format", [])),
        "original_publication_date": (d.get("original") or "")[:10],
        "reliefweb_posted_date": (d.get("created") or "")[:10],
        "primary_country": "; ".join(c.get("name", "") for c in f.get("primary_country", [])),
    }


def run_search(client: Client, search: Search) -> pd.DataFrame:
    j = client.post("reports", search.body())
    rows = [flatten(x) for x in j.get("data", [])]
    if j.get("totalCount", 0) > len(rows):
        log.warning("%s: %d results but only %d returned", search.list, j["totalCount"], len(rows))
    return pd.DataFrame(rows, columns=list(flatten({}).keys()))


def compare(found: pd.DataFrame, listed: pd.DataFrame, list_name: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Results not yet in the report list, and rows of this list the search no longer returns."""
    urls = set(listed["url"])
    new = found[~found["url"].isin(urls)]
    mine = listed[(listed["list"] == list_name) & listed["url"].str.startswith("https://reliefweb.int/report/")]
    gone = mine[~mine["url"].isin(set(found["url"]))]
    return new, gone


def new_rows(new: pd.DataFrame, listed: pd.DataFrame, list_name: str) -> pd.DataFrame:
    """New search results as report rows with include = maybe, ready for a decision."""
    n = max((int(x[1:]) for x in listed["report_id"] if re.fullmatch(r"R\d+", x)), default=0)
    rows = []
    for _, r in new.iterrows():
        n += 1
        row = dict.fromkeys(COLUMNS, "")
        fmt = r["content_format"].split("; ")[0]
        row.update(report_id=f"R{n:03d}", list=list_name, include="maybe", url=r["url"], title=r["title"],
                   source_org=r["source_org"], content_format=fmt if fmt in FORMAT_NAMES else "Other",
                   original_publication_date=r["original_publication_date"],
                   reliefweb_posted_date=r["reliefweb_posted_date"])
        rows.append(row)
    return pd.DataFrame(rows, columns=COLUMNS)


def cmd_search(add: bool, client: Client | None = None) -> None:
    client = client or Client(appname())
    OUT.mkdir(parents=True, exist_ok=True)
    listed = pd.read_csv(REPORTS, dtype=str, keep_default_na=False)
    for s in SEARCHES:
        found = run_search(client, s)
        found.to_csv(OUT / f"search_{s.list}.csv", index=False)
        new, gone = compare(found, listed, s.list)
        log.info("%s search: %d results, %d not in the report list, %d listed rows no longer returned",
                 s.list, len(found), len(new), len(gone))
        for _, r in new.iterrows():
            log.info("  new: %s  %s (%s)", r["original_publication_date"], r["title"][:80], r["source_org"])
        for _, r in gone.iterrows():
            log.info("  not returned: %s %s", r["report_id"], r["title"][:80])
        if add and len(new):
            listed = pd.concat([listed, new_rows(new, listed, s.list)], ignore_index=True)
    if add:
        listed.to_csv(REPORTS, index=False)
        errors, _ = check(listed)
        log.info("report list saved; checker: %d errors", len(errors))
    log.info("%d API calls", client.calls)


def to_markdown(item: dict, row: dict) -> str:
    """The report as a local Markdown note: citation, attachment links, and the page text."""
    f = item.get("fields", {})
    body = f.get("body") or html.unescape(re.sub(r"<[^>]+>", " ", f.get("body-html", "")))
    files = "\n".join(f"- [{x.get('filename', 'file')}]({x.get('url', '')}) ({x.get('mimetype', '')}, "
                      f"{int(x.get('filesize', 0) or 0) // 1024} KB)" for x in f.get("file", []))
    d = f.get("date", {})
    return "\n".join([
        f"# {row['report_id']}: {f.get('title', row['title'])}", "",
        "Local copy for coding only. Do not commit or share (ReliefWeb terms).", "",
        f"- Source: {'; '.join(s.get('name', '') for s in f.get('source', []))}",
        f"- Originally published: {(d.get('original') or '')[:10]}; posted on ReliefWeb: {(d.get('created') or '')[:10]}",
        f"- Countries: {'; '.join(c.get('name', '') for c in f.get('country', []))}",
        f"- Page: {f.get('url_alias', row['url'])}", "",
        *coding_block(row),
        "## Attachments", "", files or "None", "", "## Page text", "", body.strip(), "",
    ])


CODED = ["include", "exclude_reason", "geographic_level", "provinces_named", "districts_named",
         "impact_crops", "impact_livestock", "impact_pasture", "impact_water", "impact_food_security",
         "period_start", "period_end", "date_type", "reported_onset_date", "key_facts"]


def coding_block(row: dict) -> list[str]:
    """The row's current coding, with the checks to make, for a coder reviewing a draft."""
    if not row.get("coder"):
        return []
    lines = [f"## Coding to check (coder: {row['coder']}, {row.get('coded_on', '')})", "",
             "Compare each value with the report (the PDF where there is one), then fix the row in "
             "`data/reference/impact_reports.csv` and put your initials in `coder`.", "",
             "| Column | Value |", "| --- | --- |"]
    lines += [f"| `{c}` | {str(row.get(c, '') or '').replace('|', '/')} |" for c in CODED]
    lines += ["", "- [ ] Report is about drought in Zambia (or names Zambia in a regional warning)",
              "- [ ] Provinces and districts are named in the report itself, not inferred",
              "- [ ] Each impact column marked `yes` is reported as having happened (forecasts go in key_facts as Anticipated:)",
              "- [ ] `date_type` is `onset` only if the report gives the date the dry spell or impact began",
              "- [ ] Period and key facts match the report; key facts are in your own words", ""]
    return lines


PRIORITY = ["R002", "R031", "R039", "R023", "R097", "R109", "R101", "R090", "R084", "R079", "R009", "R032"]


def write_index(folder, rows: list[dict]) -> None:
    """A checklist of the draft rows, most important first, linking to each saved note."""
    drafts = [r for r in rows if r.get("coder") == "Claude (draft)"]
    order = {rid: i for i, rid in enumerate(PRIORITY)}
    drafts.sort(key=lambda r: (order.get(r["report_id"], len(order)), r["report_id"]))
    lines = ["# Draft coding to check", "",
             "Most important first: the reported onset dates, the earliest warnings, and the two WFP "
             "briefs with no impact columns. Tick a row once its coder is your initials.", ""]
    for r in drafts:
        note = f"{r['report_id']}.md"
        have = (folder / note).exists()
        lines.append(f"- [ ] [{r['report_id']}]({note if have else r['url']}) {r['list']}: "
                     f"{r['title'][:90]}{'' if have else ' (not fetched)'}")
    (folder / "_check_list.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def find_id(client: Client, url: str) -> str | None:
    j = client.post("reports", {"limit": 1, "fields": {"include": ["url_alias"]},
                                "filter": {"field": "url_alias", "value": url}})
    data = j.get("data", [])
    return str(data[0]["id"]) if data else None


def cmd_fetch(ids: list[str], pdf: bool, client: Client | None = None) -> None:
    client = client or Client(appname())
    folder = OUT / "reports"
    folder.mkdir(parents=True, exist_ok=True)
    listed = pd.read_csv(REPORTS, dtype=str, keep_default_na=False)
    known = {}
    for s in SEARCHES:  # use saved search results to skip the URL lookups where possible
        p = OUT / f"search_{s.list}.csv"
        if p.exists():
            known.update(pd.read_csv(p, dtype=str).set_index("url")["api_id"].to_dict())
    if ids:
        rows = [r for r in records(listed) if r["report_id"] in ids]
    else:
        rows = [r for r in records(listed) if r["include"] in ("yes", "maybe")]
    rows = [r for r in rows if r["url"].startswith("https://reliefweb.int/")]
    if ids and len(rows) < len(ids):
        log.warning("not ReliefWeb reports or not in the list: %s",
                    ", ".join(sorted(set(ids) - {r["report_id"] for r in rows})))
    for r in rows:
        out = folder / f"{r['report_id']}.md"
        if out.exists() and not pdf:
            log.info("%s: already fetched", r["report_id"])
            continue
        api_id = known.get(r["url"]) or find_id(client, r["url"])
        if not api_id:
            log.warning("%s: not found in the API (%s)", r["report_id"], r["url"])
            continue
        j = client.get(f"reports/{api_id}", {"fields[include][]": [
            "title", "body", "file", "date", "source.name", "country.name", "url_alias"]})
        item = j["data"][0]
        out.write_text(to_markdown(item, r), encoding="utf-8")
        log.info("%s: saved %s", r["report_id"], out.name)
        if pdf:
            for i, x in enumerate(item.get("fields", {}).get("file", [])):
                if x.get("mimetype") != "application/pdf":
                    continue
                p = folder / f"{r['report_id']}_{i + 1}.pdf"
                if p.exists():
                    continue
                client._wait()
                # Attachments are refused (404) for the project's custom User-Agent, while the
                # standard requests one works, so PDFs are fetched without the API session headers.
                resp = requests.get(x["url"], timeout=120)
                if resp.ok:
                    p.write_bytes(resp.content)
                    log.info("%s: saved %s (%d KB)", r["report_id"], p.name, len(resp.content) // 1024)
                else:
                    log.warning("%s: PDF download failed (%d)", r["report_id"], resp.status_code)
    write_index(folder, records(listed))
    log.info("%d calls; files are in %s (local only); start with _check_list.md", client.calls, folder)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    s = sub.add_parser("search", help="run both saved searches and compare with the report list")
    s.add_argument("--add", action="store_true", help="add new results to the list with include = maybe")
    f = sub.add_parser("fetch", help="save report text locally for coding")
    f.add_argument("ids", nargs="*", help="report IDs (default: every yes/maybe row)")
    f.add_argument("--pdf", action="store_true", help="also download PDF attachments")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if a.command == "search":
        cmd_search(a.add)
    else:
        cmd_fetch(a.ids, a.pdf)


if __name__ == "__main__":
    sys.exit(main())
