"""Final and Preliminary rainfall combined for current-season monitoring (methodology Section 4).

CHIRPS Final data for a month is published in the third week of the following
month. Preliminary pentads are published two days after each pentad. To keep the
current season up to date, the monitoring tables use Final data wherever it exists
and fill the months after it from Preliminary pentads:

  pentads  Preliminary pentads that have no Final pentad
  dekads   the sum of the two Preliminary pentads in each dekad (both must exist)
  months   the sum of the six Preliminary pentads in the month (all six must exist),
           so a month still in progress never gets a monthly value

Every row keeps its version ('final' or 'preliminary'). An indicator is labelled
'preliminary' if any rainfall it used is Preliminary (see monthly_versions).

The backtest and the 2023-24 replay read the Final files directly and are not
affected (Section 4 has its own rule for them).
"""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from . import config

log = logging.getLogger(__name__)

RAIN = ["rain_area_mm", "rain_crop_mm", "rain_agri_mm"]
PRELIM_FILE = "district_prelim_pentad.csv"


def _split(period: pd.Series) -> pd.DataFrame:
    p = period.astype(str).str.split("-", expand=True).astype(int)
    return p.set_axis(["year", "month", "k"], axis=1)


def _sum_groups(df: pd.DataFrame, size: int, period: pd.Series,
                product: str) -> pd.DataFrame:
    """Sum pentads in each group; keep only groups with all `size` pentads and no missing value."""
    g = df.assign(_period=period).groupby(["district_id", "_period"], sort=True)
    out = g[RAIN].sum(min_count=1)
    n = g.size()
    complete = g[RAIN].count().min(axis=1)
    keep = (n == size) & (complete == size)
    out = out[keep].copy()
    first = g[["cropland_fallback", "district_name", "province"]].first()[keep]
    out["valid_share"] = g["valid_share"].min()[keep]
    out = out.join(first).reset_index().rename(columns={"_period": "period"})
    out.insert(2, "product", product)
    out.insert(3, "version", "preliminary")
    return out


def from_prelim_pentads(prelim: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Pentads, dekads and months from the Preliminary pentads, all labelled 'preliminary'."""
    if prelim.empty:
        return prelim.copy(), prelim.copy(), prelim.copy()
    p = prelim.copy()
    p["version"] = "preliminary"
    parts = _split(p["period"])
    dekad = (parts["year"].astype(str) + "-" + parts["month"].map("{:02d}".format) + "-"
             + ((parts["k"] + 1) // 2).astype(str))
    month = parts["year"].astype(str) + "-" + parts["month"].map("{:02d}".format)
    dekads = _sum_groups(p, 2, dekad, "prelim-pentad (summed)")
    months = _sum_groups(p, 6, month, "prelim-pentad (summed)")
    return p, dekads, months


def combine(final: pd.DataFrame, prelim: pd.DataFrame) -> pd.DataFrame:
    """Final rows, plus Preliminary rows for district-periods that have no Final row."""
    if prelim is None or prelim.empty:
        return final
    have = set(zip(final["district_id"], final["period"].astype(str)))
    extra = prelim[[(d, str(p)) not in have for d, p in zip(prelim["district_id"], prelim["period"])]]
    if extra.empty:
        return final
    cols = [c for c in final.columns if c in extra.columns]
    out = pd.concat([final, extra[cols]], ignore_index=True)
    return out


def load(folder: Path = config.PROCESSED) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Monthly, dekad and pentad district rainfall: Final, extended with Preliminary data."""
    monthly = pd.read_csv(folder / "district_monthly.csv")
    dekads = pd.read_csv(folder / "district_dekad.csv")
    pentads = pd.read_csv(folder / "district_pentad.csv")
    prelim_path = folder / PRELIM_FILE
    if not prelim_path.exists():
        log.info("no %s: using Final data only", PRELIM_FILE)
        return monthly, dekads, pentads
    pp, pd_, pm = from_prelim_pentads(pd.read_csv(prelim_path))
    monthly, dekads, pentads = combine(monthly, pm), combine(dekads, pd_), combine(pentads, pp)
    for name, df in (("months", monthly), ("dekads", dekads), ("pentads", pentads)):
        pre = df.loc[df["version"] == "preliminary", "period"]
        if len(pre):
            log.info("Preliminary %s used: %s to %s", name, pre.min(), pre.max())
    return monthly, dekads, pentads


# --- version labels for the indicators -------------------------------------------

def _prelim_starts(df: pd.DataFrame, step: int) -> dict[str, list[date]]:
    """Start date of every Preliminary dekad (step 10) or pentad (step 5), by district."""
    pre = df[df["version"] == "preliminary"]
    if pre.empty:
        return {}
    parts = _split(pre["period"])
    starts = [date(int(y), int(m), (int(k) - 1) * step + 1)
              for y, m, k in zip(parts["year"], parts["month"], parts["k"])]
    out: dict[str, list[date]] = {}
    for d, s in zip(pre["district_id"], starts):
        out.setdefault(d, []).append(s)
    return out


def monthly_versions(mi: pd.DataFrame, monthly: pd.DataFrame, dekads: pd.DataFrame,
                     pentads: pd.DataFrame) -> np.ndarray:
    """'preliminary' where a monthly indicator row used any Preliminary rainfall, else 'final'.

    A row uses the months in its observed window (three months, or October to the
    month for season-to-date), and for onset and dry spells, the dekads and pentads
    from 1 October of its season to the end of the month.
    """
    pre_months = set(zip(monthly.loc[monthly["version"] == "preliminary", "district_id"],
                         monthly.loc[monthly["version"] == "preliminary", "period"].astype(str)))
    pre_sub = {}
    for src, step in ((dekads, 10), (pentads, 5)):
        for d, starts in _prelim_starts(src, step).items():
            pre_sub.setdefault(d, []).extend(starts)
    out = []
    for did, y, m, window, season in zip(mi["district_id"], mi["year"], mi["month"],
                                         mi["window"], mi["season"]):
        y, m, season = int(y), int(m), int(season)
        if window == "3-month":
            n = 3
        else:  # season-to-date: October (1 month) or October-November (2)
            n = 1 if m == 10 else 2
        used = []
        yy, mm = y, m
        for _ in range(n):
            used.append(f"{yy}-{mm:02d}")
            yy, mm = (yy - 1, 12) if mm == 1 else (yy, mm - 1)
        prelim = any((did, p) in pre_months for p in used)
        if not prelim and did in pre_sub:
            oct1 = date(season, 10, 1)
            prelim = any(s >= oct1 and (s.year, s.month) <= (y, m) for s in pre_sub[did])
        out.append("preliminary" if prelim else "final")
    return np.array(out, dtype=object)


def dekad_versions(di: pd.DataFrame, dekads: pd.DataFrame) -> np.ndarray:
    v = dekads[["district_id", "period", "version"]].copy()
    v["period"] = v["period"].astype(str)
    m = di[["district_id", "period"]].astype({"period": str}).merge(
        v, on=["district_id", "period"], how="left")
    return m["version"].fillna("final").to_numpy(dtype=object)
