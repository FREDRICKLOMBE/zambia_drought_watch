"""Validation of the replay against the declared districts."""

from datetime import date

import pandas as pd
import pytest

from zdw import config, validation as val


def test_reference_list_has_84_of_116():
    d = val.load_declared()
    assert len(d) == 116 and (d["declared_affected"] == "yes").sum() == 84
    assert d["district_name"].is_unique


def frame():
    names = pd.DataFrame({"district_id": ["A", "B", "C", "D"], "district_name": ["a", "b", "c", "d"],
                          "province": ["P"] * 4})
    declared = pd.DataFrame({"district_name": ["a", "b", "c", "d"], "declared_affected": ["yes", "yes", "no", "no"],
                             "people_in_need_class": ["", "", "", ""]})
    lead = pd.DataFrame({"district_id": ["A", "B", "C", "D"],
                         "first_watch": ["2024-01-03", "2024-03-03", "2024-02-03", ""],
                         "first_warning": ["2024-02-03", "", "", ""], "first_alert": ["", "", "", ""]})
    return val.by_district(lead, declared, names)


def test_contingency_at_the_declaration_and_season_end():
    df = frame()
    decl = date.fromisoformat(config.NATIONAL_DECLARATION)
    w = val.contingency(df, "watch", decl)
    assert (w["hits"], w["misses"], w["false_alerts"], w["correct_negatives"]) == (1, 1, 1, 1)
    assert w["pod"] == 0.5 and w["far"] == 0.5
    assert w["median_weeks_before_declaration"] == pytest.approx((decl - date(2024, 1, 3)).days / 7)
    e = val.contingency(df, "watch", None)
    assert (e["hits"], e["misses"], e["false_alerts"]) == (2, 0, 1)
    a = val.contingency(df, "alert", None)
    assert a["hits"] == 0 and pd.isna(a["far"])


def test_unknown_district_is_an_error():
    names = pd.DataFrame({"district_id": ["Z"], "district_name": ["zz"], "province": ["P"]})
    declared = pd.DataFrame({"district_name": ["a"], "declared_affected": ["yes"], "people_in_need_class": [""]})
    lead = pd.DataFrame({"district_id": ["Z"], "first_watch": [""], "first_warning": [""], "first_alert": [""]})
    with pytest.raises(SystemExit):
        val.by_district(lead, declared, names)
