"""ReliefWeb API module: search bodies, comparison and local notes, with no network."""

import pandas as pd
import pytest

from zdw import reliefweb as rw
from zdw.reports import COLUMNS, check


def test_search_bodies_match_the_codebook():
    impact, ew = rw.SEARCHES
    ci = {c["field"]: c for c in impact.body()["filter"]["conditions"]}
    ce = {c["field"]: c for c in ew.body()["filter"]["conditions"]}
    assert ci["primary_country.id"]["value"] == 256 and "primary_country.id" not in ce
    assert ci["disaster_type.id"]["value"] == 4672 and ci["language.id"]["value"] == 267
    assert ci["format.id"] == {"field": "format.id", "value": [3, 4, 5, 8, 10], "operator": "OR"}
    assert ci["date.original"]["value"]["to"].startswith("2024-06-30")
    assert ce["date.original"]["value"]["to"].startswith("2024-02-29")
    assert impact.body()["limit"] == 1000


ITEM = {"id": "4051213", "fields": {
    "title": "Agromet Update, Issue 04", "url_alias": "https://reliefweb.int/report/angola/agromet-04",
    "date": {"original": "2024-02-29T00:00:00+00:00", "created": "2024-04-01T18:46:41+00:00"},
    "source": [{"shortname": "FEWS NET", "name": "Famine Early Warning System Network"},
               {"shortname": "SADC", "name": "Southern African Development Community"}],
    "format": [{"name": "Situation Report"}], "primary_country": [{"name": "Angola"}],
    "country": [{"name": "Angola"}, {"name": "Zambia"}], "body": "A record mid-season dry spell.",
    "file": [{"filename": "a.pdf", "url": "https://reliefweb.int/attachments/x/a.pdf",
              "mimetype": "application/pdf", "filesize": "732505"}]}}


def listed():
    r = dict.fromkeys(COLUMNS, "")
    r.update(report_id="R052", list="early_warning", include="yes", url="https://reliefweb.int/report/x/old",
             title="Old", source_org="WFP", content_format="Analysis", original_publication_date="2024-01-19")
    return pd.DataFrame([r])


def test_flatten_and_compare():
    f = rw.flatten(ITEM)
    assert f["source_org"] == "FEWS NET; SADC" and f["original_publication_date"] == "2024-02-29"
    assert f["reliefweb_posted_date"] == "2024-04-01"
    new, gone = rw.compare(pd.DataFrame([f]), listed(), "early_warning")
    assert list(new["url"]) == [ITEM["fields"]["url_alias"]] and list(gone["report_id"]) == ["R052"]


def test_new_rows_continue_the_ids_and_pass_the_checker():
    df = listed()
    add = rw.new_rows(pd.DataFrame([rw.flatten(ITEM)]), df, "early_warning")
    assert list(add["report_id"]) == ["R053"] and add["include"].iloc[0] == "maybe"
    assert add["content_format"].iloc[0] == "Situation Report"
    errors, _ = check(pd.concat([df, add], ignore_index=True))
    assert errors == []


def test_markdown_note_has_citation_and_no_commit_warning():
    md = rw.to_markdown(ITEM, {"report_id": "R052", "title": "x", "url": "u"})
    assert md.startswith("# R052: Agromet Update, Issue 04")
    assert "Do not commit" in md and "a.pdf" in md and "715 KB" in md
    assert "Countries: Angola; Zambia" in md and "A record mid-season dry spell." in md
    assert "Coding to check" not in md  # no coder yet
    coded = rw.to_markdown(ITEM, {"report_id": "R052", "title": "x", "url": "u", "coder": "Claude (draft)",
                                  "include": "yes", "key_facts": "a | b"})
    assert "## Coding to check (coder: Claude (draft)" in coded and "| `key_facts` | a / b |" in coded


class FakeSession:
    def __init__(self):
        self.headers, self.calls = {}, []

    def post(self, url, params=None, json=None, timeout=None):
        self.calls.append(("POST", url, params, json))
        return FakeResp({"totalCount": 1, "data": [ITEM]})

    def get(self, url, params=None, timeout=None):
        self.calls.append(("GET", url, params))
        return FakeResp({"data": [ITEM]})


class FakeResp:
    status_code = 200
    ok = True

    def __init__(self, j):
        self._j = j

    def json(self):
        return self._j


def test_search_and_fetch_write_local_files(tmp_path, monkeypatch):
    ref = tmp_path / "impact_reports.csv"
    listed().to_csv(ref, index=False)
    monkeypatch.setattr(rw, "REPORTS", ref)
    monkeypatch.setattr(rw, "OUT", tmp_path / "rw")
    monkeypatch.setattr(rw, "PAUSE_S", 0)
    s = FakeSession()
    c = rw.Client("CBU-test", session=s)
    rw.cmd_search(add=True, client=c)
    assert all(call[2] == {"appname": "CBU-test"} for call in s.calls)
    df = pd.read_csv(ref, dtype=str, keep_default_na=False)
    assert list(df["report_id"]) == ["R052", "R053"]  # added once, by the first search
    assert (tmp_path / "rw" / "search_early_warning.csv").exists()
    rw.cmd_fetch(["R053"], pdf=False, client=c)
    assert (tmp_path / "rw" / "reports" / "R053.md").read_text(encoding="utf-8").startswith("# R053")
    assert s.calls[-1][0] == "GET" and s.calls[-1][1].endswith("/reports/4051213")
    idx = (tmp_path / "rw" / "reports" / "_check_list.md").read_text(encoding="utf-8")
    assert idx.startswith("# Draft coding to check")


def test_api_error_is_readable():
    class Bad:
        status_code = 403
        text = "forbidden"

        def json(self):
            return {"error": {"message": "Invalid appname"}}

    with pytest.raises(SystemExit, match="403: Invalid appname"):
        rw.Client._json(Bad())
