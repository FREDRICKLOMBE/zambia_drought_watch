"""Build the dbt warehouse and export the dashboard files for Tableau Public.

The dbt project is in dbt/: staging views (zdw_staging) over the tables that
`python -m zdw.db load` fills, intermediate views (zdw_intermediate), and
dashboard-ready mart tables (zdw_marts). PostgreSQL settings come from .env,
as for zdw.db.

Tableau Public cannot connect to PostgreSQL, so `export` writes each mart to
data/tableau/<name>.csv, plus the district boundaries as districts.geojson.
In Tableau Public, connect to the CSV files (Text file) and the GeoJSON
(Spatial file), and relate them on district_id.

Usage:
  python -m zdw.warehouse build    # dbt build: run every model and every test
  python -m zdw.warehouse export   # marts -> data/tableau/*.csv and districts.geojson
  python -m zdw.warehouse all      # build, then export
"""

from __future__ import annotations

import argparse
import logging
import os
import shutil
import sys

import pandas as pd

from . import config

log = logging.getLogger(__name__)
DBT_DIR = config.ROOT / "dbt"
OUT = config.DATA / "tableau"
MARTS_SCHEMA = "zdw_marts"
# mart -> export file name (without .csv)
EXPORTS = {
    "dim_districts": "districts",
    "dim_enso_month": "enso_month",
    "fct_district_month": "district_month",
    "fct_alert_levels": "alert_levels",
    "fct_dekad_rainfall": "dekad_rainfall",
    "fct_onset_seasons": "onset_seasons",
    "fct_report_timeline": "report_timeline",
    "fct_district_lead_times": "district_lead_times",
    "fct_backtest_season_skill": "backtest_season_skill",
    "fct_followup_ranking": "followup_ranking",
    "fct_validation_2023_24": "validation_2023_24",
    "alert_level_checks": "alert_level_checks",
    "fct_catchment_month": "catchment_month",
    "fct_deficit_emergence_2023_24": "deficit_emergence_2023_24",
    "fct_province_deficit_2023_24": "province_deficit_2023_24",
    "fct_impact_sectors_2023_24": "impact_sectors_2023_24",
    "fct_timeline_2023_24": "timeline_2023_24",
}


def load_env() -> None:
    try:
        from dotenv import load_dotenv
        load_dotenv(config.ROOT / ".env")
    except ImportError:
        pass
    if not os.environ.get("POSTGRES_USER"):
        raise SystemExit("POSTGRES_USER is empty: copy .env.example to .env and fill it in")


def build() -> None:
    """Run `dbt build` (models and tests) on the project in dbt/."""
    load_env()
    try:
        from dbt.cli.main import dbtRunner
    except ImportError:
        raise SystemExit("dbt is not installed: pip install -r requirements.txt")
    # --full-refresh reloads the seeds from scratch, so a seed file whose columns changed
    # (dbt/seeds/alert_level_checks.csv) never fails against an older table.
    args = ["build", "--full-refresh", "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)]
    res = dbtRunner().invoke(args)
    if not res.success:
        raise SystemExit("dbt build failed: read the messages above (a failing test names the model)")
    log.info("dbt build passed: marts are in schema %s", MARTS_SCHEMA)


def export() -> None:
    """Write each mart to data/tableau/<name>.csv for Tableau Public."""
    from .db import connect
    load_env()
    OUT.mkdir(parents=True, exist_ok=True)
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = %s",
                    (MARTS_SCHEMA,))
        have = {r[0] for r in cur.fetchall()}
        missing = [m for m in EXPORTS if m not in have]
        if missing:
            raise SystemExit(f"marts missing ({', '.join(missing)}): run `python -m zdw.warehouse build` first")
        for mart, name in EXPORTS.items():
            cur.execute(f"SELECT * FROM {MARTS_SCHEMA}.{mart}")
            df = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
            # Plain values Tableau reads without fuss: ISO dates, TRUE/FALSE, empty for missing
            for c in df.columns:
                if df[c].dtype == bool or (df[c].dtype == object
                                           and df[c].map(lambda v: isinstance(v, bool)).any()):
                    df[c] = df[c].map({True: "TRUE", False: "FALSE"})
            df.to_csv(OUT / f"{name}.csv", index=False, na_rep="")
            log.info("wrote %s.csv: %d rows", name, len(df))
    geo = config.PROCESSED / "districts.geojson"
    if geo.exists():
        shutil.copyfile(geo, OUT / "districts.geojson")
        log.info("wrote districts.geojson")
    else:
        log.warning("no %s: run python -m zdw.boundaries for the map layer", geo.name)
    poly = config.PROCESSED / "catchment_upper_zambezi.geojson"
    if poly.exists():
        shutil.copyfile(poly, OUT / "catchment_upper_zambezi.geojson")
        log.info("wrote catchment_upper_zambezi.geojson")
    drafts = pd.read_csv(OUT / "report_timeline.csv")["is_draft"].astype(str).str.upper().eq("TRUE").sum()
    if drafts:
        log.warning("report_timeline.csv has %d rows not yet checked by a person (is_draft = TRUE): "
                    "filter them out, or check them before publishing", drafts)
    log.info("files are in %s: Tableau Public publishes its data, so only share checked results", OUT)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["build", "export", "all"])
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if a.command in ("build", "all"):
        build()
    if a.command in ("export", "all"):
        export()


if __name__ == "__main__":
    sys.exit(main())
