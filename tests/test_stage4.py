"""Stage 4 tests: the impact report list checker."""

import pandas as pd
import pytest

from zdw import reports


def row(**kw):
    r = {c: None for c in reports.COLUMNS}
    r.update(report_id="R001", list="impact", include="yes", url="https://example.org/r1",
             title="T", source_org="OCHA", content_format="Appeal",
             original_publication_date="2024-05-07")
    r.update(kw)
    return r


DISTRICTS = {"Choma", "Monze", "Kalabo"}


def run(*rows, crosswalk=None):
    return reports.check(pd.DataFrame(list(rows)), DISTRICTS, crosswalk or {})


def test_template_file_is_valid():
    df = pd.read_csv(reports.REPORTS, dtype=str, keep_default_na=False)
    errors, warnings = reports.check(df, None, {})
    assert errors == []
    assert list(df.columns) == reports.COLUMNS


def test_complete_row_passes():
    e, w = run(row(geographic_level="district", provinces_named="Southern", districts_named="Choma; monze",
                   impact_crops="yes", date_type="publication", coder="FL", coded_on="2026-12-14"))
    assert e == [] and w == []


def test_errors_are_caught():
    e, _ = run(
        row(report_id="1", list="impacts", original_publication_date="07/05/2024"),
        row(report_id="R002", url="https://example.org/r1", include="no"),
        row(report_id="R003", url="https://example.org/r3", geographic_level="district",
            districts_named="Atlantis", provinces_named="Copper Belt"),
        row(report_id="R004", url="https://example.org/r4", date_type="onset",
            document_date="2024-06-01"),
    )
    text = "\n".join(e)
    assert "report_id must look like R001" in text
    assert "list = 'impacts'" in text
    assert "not a YYYY-MM-DD date" in text
    assert "duplicate url" in text
    assert "exclude_reason is required" in text
    assert "unknown district(s): Atlantis" in text
    assert "unknown province(s): Copper Belt" in text
    assert "reported_onset_date is required" in text
    assert "document_date is after original_publication_date" in text


def test_crosswalk_accepts_other_spellings():
    r = row(geographic_level="district", districts_named="Kalabo; Mazabuka Dist.",
            date_type="publication", coder="FL", coded_on="2026-12-14", impact_water="yes")
    e, _ = run(r)
    assert any("Mazabuka Dist." in x for x in e)
    e, _ = reports.check(pd.DataFrame([r]), DISTRICTS | {"Mazabuka"}, {"mazabuka dist.": "Mazabuka"})
    assert e == []
    res = reports.resolve_districts(pd.DataFrame([r]), {"mazabuka dist.": "Mazabuka"}, DISTRICTS | {"Mazabuka"})
    assert sorted(res["district_name"]) == ["Kalabo", "Mazabuka"]


def test_geography_warnings_and_copy_guard():
    _, w = run(row(geographic_level="national", districts_named="Choma", date_type="publication",
                   coder="FL", coded_on="2026-12-14", impact_crops="yes", key_facts="x" * 400))
    text = "\n".join(w)
    assert "districts are named but geographic_level is national" in text
    assert "key_facts is longer" in text


def test_check_is_the_default_command(monkeypatch):
    called = []
    monkeypatch.setattr(reports, "check", lambda *a, **k: called.append(1) or ([], []))
    monkeypatch.setattr(reports, "official_districts", lambda: None)
    reports.main([])
    assert called == [1]


def test_confirm_stamps_checked_rows_only():
    import pandas as pd
    import pytest
    base = {c: "" for c in reports.COLUMNS}
    coded = dict(base, report_id="R001", list="impact", include="yes", url="u1", title="T", source_org="O",
                 content_format="Appeal", original_publication_date="2024-03-04", geographic_level="national",
                 impact_crops="yes", period_start="2024-01-01", period_end="2024-03-04",
                 date_type="publication", key_facts="k", coder=reports.DRAFT, coded_on="2026-12-14")
    excluded = dict(base, report_id="R002", list="impact", include="no", exclude_reason="x", url="u2")
    df = pd.DataFrame([coded, excluded])
    out, msgs = reports.confirm(df, ["R001", "R002", "R999"], "FL", "2026-12-15")
    assert out.loc[0, "coder"] == "FL" and out.loc[0, "coded_on"] == "2026-12-15"
    assert out.loc[1, "coder"] == "" and "skipped" in msgs[1] and "not in the list" in msgs[2]
    assert df.loc[0, "coder"] == reports.DRAFT  # the input is not changed
    with pytest.raises(SystemExit):
        reports.confirm(df, ["R001"], "Claude (draft)", "2026-12-15")
    with pytest.raises(SystemExit):
        reports.confirm(df, ["R001"], "FL", "15/12/2026")
