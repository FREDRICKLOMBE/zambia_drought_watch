"""Stage 4 tests: the impact timeline and report lead times."""

import pandas as pd

from zdw import reports, timeline


def row(**kw):
    r = {c: "" for c in reports.COLUMNS}
    r.update(report_id="R001", list="impact", include="yes", url="https://example.org/r1", title="T",
             source_org="OCHA", content_format="Appeal", original_publication_date="2024-03-04",
             geographic_level="province", provinces_named="Southern", date_type="publication",
             coder="FL", coded_on="2026-12-14")
    r.update(kw)
    return r


LEAD = pd.DataFrame([
    {"district_id": "D1", "province": "Southern", "district_name": "Choma", "first_watch": "2023-10-03",
     "first_watch_observed": "2024-02-03", "first_warning": "2024-03-03", "first_alert": ""},
    {"district_id": "D2", "province": "Northern", "district_name": "Kasama", "first_watch": "2023-10-03",
     "first_watch_observed": "", "first_warning": "", "first_alert": ""},
])


def test_event_date_rule():
    assert timeline.event_date(row()) == ("2024-03-04", "original publication")
    assert timeline.event_date(row(document_date="2024-02-20")) == ("2024-02-20", "document date")
    assert timeline.event_date(row(date_type="onset", reported_onset_date="2024-01-20",
                                   document_date="2024-02-20")) == ("2024-01-20", "reported onset")


def test_drafts_and_excluded_rows_are_left_out():
    df = pd.DataFrame([row(), row(report_id="R002", url="u2", coder=timeline.DRAFT),
                       row(report_id="R003", url="u3", include="no", exclude_reason="x"),
                       row(report_id="R004", url="u4", coder="", coded_on="")])
    assert list(timeline.build_timeline(df)["report_id"]) == ["R001"]
    assert list(timeline.build_timeline(df, include_drafts=True)["report_id"]) == ["R001", "R002"]


def test_names_zambia_flag():
    df = pd.DataFrame([row(list="early_warning", geographic_level="regional", provinces_named="",
                           key_facts="Anticipated: dry season. The page highlights do not name Zambia")])
    assert not timeline.build_timeline(df)["names_zambia"].iloc[0]


def test_district_lead_times_use_province_and_both_dates():
    df = pd.DataFrame([
        row(date_type="onset", reported_onset_date="2024-01-20"),        # Southern, published 4 Mar
        row(report_id="R002", url="u2", geographic_level="national", provinces_named=""),  # not spread
    ])
    dl = timeline.district_lead_times(timeline.build_timeline(df), LEAD).set_index("district_id")
    choma = dl.loc["D1"]
    assert choma["named_as"] == "province" and choma["reports_naming"] == 1
    assert choma["first_report_date"] == "2024-01-20" and choma["first_published_date"] == "2024-03-04"
    assert choma["watch_observed_lead_weeks"] == -2.0          # 3 Feb -> 20 Jan
    assert choma["watch_observed_lead_weeks_published"] == 4.3  # 3 Feb -> 4 Mar
    assert pd.isna(choma["alert_lead_weeks"])                   # no alert
    assert dl.loc["D2", "reports_naming"] == 0 and pd.isna(dl.loc["D2", "watch_lead_weeks"])


def test_district_named_directly():
    df = pd.DataFrame([row(geographic_level="district", districts_named="choma")])
    dl = timeline.district_lead_times(timeline.build_timeline(df), LEAD).set_index("district_id")
    assert dl.loc["D1", "named_as"] == "district"


def test_summary_marks_provisional_runs():
    df = pd.DataFrame([row(coder=timeline.DRAFT)])
    t = timeline.build_timeline(df, include_drafts=True)
    text = timeline.summary(t, timeline.district_lead_times(t, LEAD), include_drafts=True)
    assert "Provisional" in text and "1 of 2 districts" in text
