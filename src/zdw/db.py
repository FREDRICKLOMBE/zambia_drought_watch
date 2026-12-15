"""Load the pipeline outputs into PostgreSQL and check the SQL indicators.

Connection settings come from .env (POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB,
POSTGRES_USER, POSTGRES_PASSWORD).

Usage:
  python -m zdw.db init    # create the database if needed, then tables and views
  python -m zdw.db load    # replace the table contents with data/processed/*.csv
  python -m zdw.db check   # compare the SQL views with the Python indicators
"""

from __future__ import annotations

import argparse
import io
import logging
import os
import sys

import numpy as np
import pandas as pd

from . import config, current

log = logging.getLogger(__name__)
SQL_DIR = config.ROOT / "sql"
TOLERANCE_MM = 1e-3  # CSVs hold rainfall to 3 decimals and indicators to 4


def settings() -> dict:
    try:
        from dotenv import load_dotenv
        load_dotenv(config.ROOT / ".env")
    except ImportError:
        pass
    s = {
        "host": os.environ.get("POSTGRES_HOST", "localhost"),
        "port": int(os.environ.get("POSTGRES_PORT", "5432")),
        "dbname": os.environ.get("POSTGRES_DB", "zambia_drought_watch"),
        "user": os.environ.get("POSTGRES_USER") or None,
        "password": os.environ.get("POSTGRES_PASSWORD") or None,
    }
    if not s["user"]:
        raise SystemExit("POSTGRES_USER is empty: copy .env.example to .env and fill it in")
    return s


def connect(dbname: str | None = None):
    import psycopg2
    s = settings()
    if dbname:
        s["dbname"] = dbname
    return psycopg2.connect(**s)


def init() -> None:
    import psycopg2
    s = settings()
    try:
        connect().close()
    except psycopg2.OperationalError as e:
        if "does not exist" not in str(e):
            raise
        log.info("creating database %s", s["dbname"])
        conn = connect("postgres")
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(f'CREATE DATABASE "{s["dbname"]}"')
        conn.close()
    with connect() as conn, conn.cursor() as cur:
        for name in ("schema.sql", "indicators.sql"):
            cur.execute((SQL_DIR / name).read_text(encoding="utf-8"))
            log.info("ran sql/%s", name)


# --- load ---------------------------------------------------------------------

def _dates(df: pd.DataFrame, parts: int, step: int, last: int) -> pd.DataFrame:
    """start_date, end_date and sub-period number from a 'YYYY-MM-K' period."""
    p = df["period"].astype(str).str.split("-", expand=True).astype(int)
    k = p[2]
    month = pd.to_datetime(dict(year=p[0], month=p[1], day=1))
    start = month + pd.to_timedelta(step * (k - 1), unit="D")
    month_end = month + pd.offsets.MonthEnd(0)
    end = np.where(k < last, start + pd.to_timedelta(step - 1, unit="D"), month_end)
    out = df.copy()
    out["start_date"] = start.dt.date
    out["end_date"] = pd.to_datetime(end).date
    out["k"] = k
    return out


def tables() -> dict[str, pd.DataFrame]:
    P = config.PROCESSED
    # fail fast if the indicators were made before Stage 3 added columns
    cols = pd.read_csv(P / "indicators_monthly.csv", nrows=0).columns
    stale = [c for c in ("p10_mm", "below_p10", "dry_spell_decfeb_days", "data_version")
             if c not in cols]
    if stale:
        raise SystemExit(f"indicators_monthly.csv was made by older code (missing {', '.join(stale)}): "
                         "run `python -m zdw.indicators`, then `python -m zdw.db init` and load again")
    summary = pd.read_csv(P / "district_cropland_summary.csv")
    import geopandas as gpd
    districts = pd.DataFrame(gpd.read_file(P / "districts.geojson").drop(columns="geometry"))
    d = districts.merge(summary.drop(columns=["district_name", "province"], errors="ignore"),
                        on="district_id", how="left")
    out = {"districts": d[["district_id", "district_name", "province", "province_overlap",
                           "cropland_share", "n_cells", "n_crop_cells", "n_effective_crop_cells",
                           "cropland_fallback"]]}
    rain_cols = ["version", "rain_area_mm", "rain_crop_mm", "rain_agri_mm", "valid_share"]

    # Final rainfall, extended with Preliminary pentads where they exist (zdw.current)
    m, dk_raw, pt_raw = current.load(P)
    m["month_start"] = pd.to_datetime(m["period"] + "-01").dt.date
    out["rainfall_monthly"] = m[["district_id", "month_start"] + rain_cols]
    dk = _dates(dk_raw, 3, 10, 3).rename(columns={"k": "dekad"})
    out["rainfall_dekad"] = dk[["district_id", "start_date", "end_date", "dekad"] + rain_cols]
    pt = _dates(pt_raw, 3, 5, 6).rename(columns={"k": "pentad"})
    out["rainfall_pentad"] = pt[["district_id", "start_date", "end_date", "pentad"] + rain_cols]

    mi = pd.read_csv(P / "indicators_monthly.csv")
    mi["month_start"] = pd.to_datetime(mi["period"] + "-01").dt.date
    mi = mi.rename(columns={"season_label": "season", "window": "window_type"})
    out["indicators_monthly"] = mi[[
        "district_id", "month_start", "season", "window_type", "monthly_mm", "obs_total_mm",
        "p20_mm", "n_base", "percentile_rank", "below_p20", "zero_threshold", "spi3",
        "deficit_duration_months", "onset_status", "onset_date", "onset_delay_days",
        "dry_spell_days", "current_dry_run_days", "base_period",
        "p10_mm", "below_p10", "dry_spell_decfeb_days", "data_version"]]
    if (P / "indicators_monthly_area.csv").exists():
        ma = pd.read_csv(P / "indicators_monthly_area.csv")
        ma["month_start"] = pd.to_datetime(ma["period"] + "-01").dt.date
        ma = ma.rename(columns={"season_label": "season", "window": "window_type"})
        out["indicators_monthly_area"] = ma[out["indicators_monthly"].columns]
    else:
        log.warning("no indicators_monthly_area.csv: rerun `python -m zdw.indicators` for the "
                    "pasture and water indicators")
    di = _dates(pd.read_csv(P / "indicators_dekad.csv"), 3, 10, 3)
    out["indicators_dekad"] = di[["district_id", "start_date", "season", "rain_mm", "median_mm",
                                  "pct_of_median", "diff_from_median_mm", "low_climatology"]
                                 + (["data_version"] if "data_version" in di else [])]
    on = pd.read_csv(P / "onset_seasons.csv").rename(columns={"season_label": "season"})
    out["onset_seasons"] = on[["district_id", "season", "status", "onset_date", "confirmed_date",
                               "onset_doy", "median_onset_doy", "onset_delay_days"]]
    # Stage 3 outputs, if the backtest has been run
    if (P / "backtest_predictions.csv").exists():
        b = pd.read_csv(P / "backtest_predictions.csv")
        b["target_month_start"] = pd.to_datetime(dict(year=b["year"], month=b["month"], day=1)).dt.date
        b["label"] = b["label"].map({1.0: True, 0.0: False})
        out["backtest_predictions"] = b[[
            "fold", "district_id", "season", "target_month_start", "issue_date", "data_version",
            "target_mm", "p20_target_mm", "label", "prob_model", "cutoff", "flag_model",
            "prob_climatology", "flag_persistence"]]
    if (P / "replay_2023_24.csv").exists():
        r = pd.read_csv(P / "replay_2023_24.csv")
        r["level"] = r["level"].fillna("None")  # pandas reads the level "None" as missing
        r["target_month_start"] = pd.to_datetime(dict(year=r["year"], month=r["month"], day=1)).dt.date
        out["replay_2023_24"] = r[[
            "district_id", "target_month_start", "issue_date", "level", "triggers", "obs_total_mm",
            "p20_mm", "p10_mm", "deficit_duration_months", "dry_spell_decfeb_days", "prob_model",
            "flag_model"] + [c for c in ("nino34_anom_c", "enso_phase") if c in r]]
    if (P / "nino34_monthly.csv").exists():
        out["nino34_monthly"] = pd.read_csv(P / "nino34_monthly.csv")[["year", "month", "nino34_c"]]
    # Stage 4 outputs, if zdw.timeline has been run
    if (P / "report_timeline.csv").exists():
        t = pd.read_csv(P / "report_timeline.csv", dtype=str, keep_default_na=False)
        cols = ["report_id", "list", "event_date", "date_basis", "weeks_before_declaration",
                "published_date", "geographic_level", "provinces_named", "districts_named", "names_zambia",
                "source_org", "title", "url", "impact_crops", "impact_livestock", "impact_pasture",
                "impact_water", "impact_food_security", "key_facts", "draft"]
        if set(cols) - set(t.columns):
            raise SystemExit("report_timeline.csv is from an older version: rerun `python -m zdw.timeline` "
                             "(with --include-drafts if your rows are still drafts), then load again")
        out["report_timeline"] = t[cols]
    if (P / "catchment_monthly.csv").exists():
        c = pd.read_csv(P / "catchment_monthly.csv")
        c["month_start"] = pd.to_datetime(c["period"] + "-01").dt.date
        c = c.rename(columns={"season_label": "season", "window": "window_type"})
        out["catchment_monthly"] = c[[
            "catchment_id", "month_start", "season", "window_type", "monthly_mm", "obs_total_mm",
            "p20_mm", "p10_mm", "n_base", "percentile_rank", "spi3", "below_p20", "below_p10",
            "deficit_duration_months", "valid_share", "data_version", "base_period"]]
    # 2023-24 deficit emergence and impacts by sector, if zdw.impacts has been run
    if (P / "deficit_districts_2023_24.csv").exists():
        d = pd.read_csv(P / "deficit_districts_2023_24.csv", dtype={"district_id": str})
        for c in ("first_p20_month", "first_p10_month"):
            d[c] = pd.to_datetime(d[c] + "-01", errors="coerce").dt.date
        out["deficit_districts_2023_24"] = d[[
            "district_id", "series", "first_p20_month", "first_p20_visible", "first_p10_month",
            "first_p10_visible", "months_below_p20", "longest_run_p20", "months_below_p10"]]
    if (P / "deficit_provinces_2023_24.csv").exists():
        d = pd.read_csv(P / "deficit_provinces_2023_24.csv")
        d["month_start"] = pd.to_datetime(d["period"] + "-01").dt.date
        out["deficit_provinces_2023_24"] = d[[
            "series", "province", "month_start", "districts", "below_p20", "below_p10", "share_p20", "share_p10"]]
    if (P / "impact_sectors_2023_24.csv").exists():
        d = pd.read_csv(P / "impact_sectors_2023_24.csv", dtype=str, keep_default_na=False)
        for c in ("catchment_first_p20_visible", "weeks_catchment_before_report"):
            if c not in d:
                d[c] = ""
        out["impact_sectors_2023_24"] = d[[
            "report_id", "sector", "source_org", "geographic_level", "area", "area_districts", "published",
            "reported_onset", "series", "deficit_first_visible", "deficit_median_visible",
            "share_below_p20_by_report", "median_months_below_p20", "weeks_deficit_before_report",
            "catchment_first_p20_visible", "weeks_catchment_before_report"]]
    declared = config.REFERENCE / "declared_districts_2024.csv"
    if declared.exists() and "districts" in out:
        d = pd.read_csv(declared, dtype=str, keep_default_na=False)
        d = d.merge(out["districts"][["district_id", "district_name"]], on="district_name", how="inner")
        d["declared_affected"] = d["declared_affected"] == "yes"
        out["declared_districts_2024"] = d[["district_id", "declared_affected", "people_in_need_class"]]
    if (P / "report_lead_times.csv").exists():
        lt = pd.read_csv(P / "report_lead_times.csv")
        out["report_lead_times"] = lt[["district_id", "first_report_date", "first_report_id", "named_as",
                                       "reports_naming", "first_published_date"] + [
            f"{x}{s}" for lvl in ("watch", "warning", "alert")
            for x, s in ((f"first_{lvl}", ""), (f"{lvl}_lead_weeks", ""), (f"{lvl}_lead_weeks", "_published"))]]
    return out


LOAD_ORDER = ["districts", "rainfall_monthly", "rainfall_dekad", "rainfall_pentad",
              "indicators_monthly", "indicators_monthly_area", "indicators_dekad", "onset_seasons",
              "backtest_predictions", "replay_2023_24", "nino34_monthly",
              "report_timeline", "report_lead_times", "declared_districts_2024",
              "catchment_monthly", "deficit_districts_2023_24", "deficit_provinces_2023_24",
              "impact_sectors_2023_24"]


def load() -> None:
    data = tables()
    with connect() as conn, conn.cursor() as cur:
        cur.execute("TRUNCATE " + ", ".join(f"zdw.{t}" for t in LOAD_ORDER))
        for t in LOAD_ORDER:
            if t not in data:
                log.info("skipped zdw.%s: no file yet", t)
                continue
            df = data[t]
            buf = io.StringIO()
            df.to_csv(buf, index=False, header=False, na_rep="")
            buf.seek(0)
            cols = ", ".join(df.columns)
            cur.copy_expert(f"COPY zdw.{t} ({cols}) FROM STDIN WITH (FORMAT csv, NULL '')", buf)
            log.info("loaded zdw.%s: %d rows", t, len(df))
    log.info("all tables replaced in one transaction")


# --- check --------------------------------------------------------------------

CHECK_SQL = """
SELECT i.district_id, i.month_start,
       i.obs_total_mm AS py_obs, d.obs_total_mm AS sql_obs,
       i.p20_mm AS py_p20, d.p20_mm AS sql_p20,
       i.percentile_rank AS py_rank, r.percentile_rank AS sql_rank,
       i.below_p20 AS py_below, d.below_p20 AS sql_below,
       i.deficit_duration_months AS py_dur, d.deficit_duration_months AS sql_dur
FROM zdw.indicators_monthly i
FULL JOIN zdw.v_deficit d USING (district_id, month_start)
LEFT JOIN zdw.v_percentile_rank r USING (district_id, month_start)
"""


def compare(df: pd.DataFrame) -> dict:
    """Disagreements between the Python and SQL indicators."""
    def gap(a, b):
        a, b = df[a].astype(float), df[b].astype(float)
        both_nan = a.isna() & b.isna()
        return ((a - b).abs().fillna(np.inf).where(~both_nan, 0))
    near_threshold = (df["py_obs"] - df["py_p20"]).abs() <= TOLERANCE_MM
    return {
        "observed total differs": int((gap("py_obs", "sql_obs") > TOLERANCE_MM).sum()),
        "P20 threshold differs": int((gap("py_p20", "sql_p20") > TOLERANCE_MM).sum()),
        "percentile rank differs": int((gap("py_rank", "sql_rank") > 0.01).sum()),
        "below-P20 flag differs": int(((df["py_below"] != df["sql_below"]) & ~near_threshold).sum()),
        "deficit duration differs": int(((df["py_dur"] != df["sql_dur"]) & ~near_threshold).sum()),
    }


def check() -> int:
    with connect() as conn, conn.cursor() as cur:
        cur.execute(CHECK_SQL)
        df = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
    result = {"rows only in one source": int(df["py_dur"].isna().sum() + df["sql_dur"].isna().sum())}
    result.update(compare(df.dropna(subset=["py_dur", "sql_dur"])))
    log.info("compared %d district-months", len(df))
    bad = 0
    for k, v in result.items():
        log.info("  %-26s %d", k, v)
        bad += v
    if bad:
        log.error("SQL and Python indicators disagree: see the counts above")
        return 1
    log.info("SQL and Python indicators agree")
    return 0


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["init", "load", "check"])
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if a.command == "init":
        init()
    elif a.command == "load":
        load()
    else:
        sys.exit(check())


if __name__ == "__main__":
    main()
