"""Tests for the 2023-24 deficit timeline and the sector comparison (zdw.impacts)."""

import pandas as pd

from zdw import impacts, reports

DISTRICTS = pd.DataFrame([
    {"district_id": "D1", "district_name": "Kalabo", "province": "Western"},
    {"district_id": "D2", "district_name": "Mongu", "province": "Western"},
    {"district_id": "D3", "district_name": "Kasama", "province": "Northern"},
])


def ind(flags: dict[str, list[bool]], p10: dict[str, list[bool]] | None = None) -> pd.DataFrame:
    rows = []
    for did, f in flags.items():
        for i, m in enumerate(impacts.MONTHS):
            rows.append({"district_id": did, "period": m, "below_p20": f[i],
                         "below_p10": (p10 or {}).get(did, [False] * 7)[i]})
    return pd.DataFrame(rows)


IND = ind({"D1": [False, True, True, False, True, True, True],
           "D2": [False, False, False, True, True, True, False],
           "D3": [False] * 7},
          {"D1": [False, False, False, False, True, True, False]})


def report(**kw):
    r = {c: "" for c in reports.COLUMNS}
    r.update(report_id="R001", list="impact", include="yes", url="u", title="T", source_org="IFRC",
             content_format="Appeal", original_publication_date="2024-04-02", geographic_level="district",
             districts_named="Kalabo", impact_crops="yes", impact_water="yes", date_type="publication",
             coder="FL", coded_on="2026-12-15")
    r.update(kw)
    return r


def test_issue_date_is_third_of_next_month():
    assert impacts.issue_date("2023-11").isoformat() == "2023-12-03"
    assert impacts.issue_date("2023-12").isoformat() == "2024-01-03"


def test_district_deficits_first_month_duration_and_run():
    d = impacts.district_deficits(IND, DISTRICTS, "crop").set_index("district_id")
    assert d.at["D1", "first_p20_month"] == "2023-11"
    assert d.at["D1", "first_p20_visible"] == "2023-12-03"
    assert d.at["D1", "months_below_p20"] == 5 and d.at["D1", "longest_run_p20"] == 3
    assert d.at["D1", "first_p10_month"] == "2024-02"
    assert d.at["D3", "first_p20_month"] == "" and d.at["D3", "months_below_p20"] == 0


def test_province_shares():
    p = impacts.province_shares(IND, DISTRICTS, "crop").set_index(["province", "period"])
    assert p.at[("Western", "2023-11"), "share_p20"] == 0.5
    assert p.at[("Western", "2024-02"), "share_p20"] == 1.0
    assert p.at[("Northern", "2024-02"), "share_p20"] == 0.0


def test_report_area_districts_then_provinces_then_all():
    assert impacts.report_area(report(), DISTRICTS, {})[0] == ["D1"]
    assert impacts.report_area(report(districts_named="", provinces_named="Western"), DISTRICTS, {})[0] == ["D1", "D2"]
    assert len(impacts.report_area(report(districts_named="", geographic_level="national"), DISTRICTS, {})[0]) == 3
    assert impacts.report_area(report(districts_named="Kalabo Dist"), DISTRICTS, {"Kalabo Dist": "Kalabo"})[0] == ["D1"]


def test_compare_uses_checked_impact_reports_and_sector_series():
    dd = {"crop": impacts.district_deficits(IND, DISTRICTS, "crop"),
          "area": impacts.district_deficits(IND.assign(below_p20=False), DISTRICTS, "area")}
    df = pd.DataFrame([report(), report(report_id="R002", coder=impacts.DRAFT),
                       report(report_id="R003", list="early_warning")])
    cat = {"catchment_first_p20_visible": "2023-12-03"}
    c = impacts.compare_reports(df, dd, DISTRICTS, {}, cat)
    assert set(c["report_id"]) == {"R001"}
    crops = c[c["sector"] == "crops"].iloc[0]
    assert crops["series"] == "crop" and crops["deficit_median_visible"] == "2023-12-03"
    assert crops["weeks_deficit_before_report"] == 17.3 and crops["share_below_p20_by_report"] == 1.0
    water = c[c["sector"] == "water"].iloc[0]
    assert water["series"] == "area" and water["deficit_median_visible"] == ""
    assert water["weeks_catchment_before_report"] == 17.3
    s = impacts.sector_summary(c).set_index("sector")
    assert s.at["crops", "reports"] == 1 and s.at["livestock", "reports"] == 0
    assert s.at["crops", "earliest_stated_onset"] == ""
