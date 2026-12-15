"""Tests for the one-district demo (zdw.demo)."""

import pandas as pd

from zdw import demo, reports


def test_first_dates_count_higher_levels():
    r = pd.DataFrame({"issue_date": ["2023-11-03", "2023-12-03", "2024-02-03"],
                      "level": [None, "Warning", "Alert"]})
    f = demo.first_dates(r)
    assert f == {"Watch": "2023-12-03", "Warning": "2023-12-03", "Alert": "2024-02-03"}


def test_reports_for_uses_checked_rows_naming_district_or_province():
    base = {c: "" for c in reports.COLUMNS}
    rows = [dict(base, report_id="R1", include="yes", coder="FL", districts_named="Kalabo"),
            dict(base, report_id="R2", include="yes", coder="FL", provinces_named="Western"),
            dict(base, report_id="R3", include="yes", coder="Claude (draft)", districts_named="Kalabo"),
            dict(base, report_id="R4", include="yes", coder="FL", provinces_named="Southern")]
    got = demo.reports_for("Kalabo", "Western", pd.DataFrame(rows)).set_index("report_id")["named_as"]
    assert got.to_dict() == {"R1": "district", "R2": "province"}
