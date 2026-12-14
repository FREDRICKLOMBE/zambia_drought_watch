"""Stage 5 tests: the dbt project and the Tableau export list stay in step."""

from pathlib import Path

import yaml

from zdw import config, warehouse

DBT = Path(__file__).resolve().parents[1] / "dbt"


def test_every_mart_is_exported_and_every_export_is_a_mart():
    marts = {p.stem for p in (DBT / "models" / "marts").glob("*.sql")}
    marts |= {p.stem for p in (DBT / "seeds").glob("*.csv")}
    assert marts == set(warehouse.EXPORTS)
    assert len(set(warehouse.EXPORTS.values())) == len(warehouse.EXPORTS)


def test_every_staging_source_is_a_loaded_table():
    from zdw import db
    src = yaml.safe_load((DBT / "models" / "staging" / "_sources.yml").read_text())
    tables = {t["name"] for t in src["sources"][0]["tables"]}
    assert tables <= set(db.LOAD_ORDER)


def test_dbt_vars_match_config():
    v = yaml.safe_load((DBT / "dbt_project.yml").read_text())["vars"]
    assert v["declaration_date"] == config.NATIONAL_DECLARATION
    assert v["base_first_year"] == config.BASE_FIRST_YEAR
    assert v["base_last_year"] == config.BASE_LAST_YEAR
    assert v["case_study_season"] == f"{config.CASE_STUDY_SEASON}-{(config.CASE_STUDY_SEASON + 1) % 100:02d}"


def test_profile_has_no_secrets():
    text = (DBT / "profiles.yml").read_text()
    assert "env_var('POSTGRES_PASSWORD'" in text and "password: \"{{" in text
