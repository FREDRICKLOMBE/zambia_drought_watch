"""Drought indicators from the district rainfall tables (methodology Section 3).

All indicators use the agricultural series (config.INDICATOR_SERIES): cropland-
weighted rainfall, or area-weighted where the cropland fallback applies.

Every function that needs a base period takes it as `base_years`: a Base, or
a (first, last) tuple of calendar years. The command below uses the operational
base period, 1991-2020 by calendar year. The backtest (Stage 3) passes
Base(first, last, by="season") so thresholds come from its training seasons only.

Outputs (data/processed/):
  indicators_monthly.csv  one row per district and rainy-season month (Oct-Apr),
                          with every value as known at the end of that month
  indicators_dekad.csv    dekadal deficit for every rainy-season dekad
  onset_seasons.csv       season onset, confirmation date and delay per season
  indicator_limits.csv    how often each working limit was hit (for review)
  indicators_monthly_area.csv  the monthly indicators again from whole-district
                          (area-weighted) rainfall, for pasture and water (Section 1)

The command extends the Final rainfall with Preliminary pentads where
district_prelim_pentad.csv exists (zdw.current), and labels each monthly and
dekad row 'final' or 'preliminary'.

Usage:
  python -m zdw.indicators
"""

from __future__ import annotations

import calendar
import logging
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd
from scipy import stats

from . import config, current

log = logging.getLogger(__name__)

RAINY = set(config.RAINY_MONTHS)


@dataclass(frozen=True)
class Base:
    """A base period (methodology Section 2).

    by="year":   a month is in it when its calendar year is in [first, last];
                 a season when both its years are (operational: 1991-2020).
    by="season": a month or season is in it when its season start year is in
                 [first, last] (backtest folds: the training seasons).
    """

    first: int
    last: int
    by: str = "year"

    def months(self, year, month) -> np.ndarray:
        year, month = np.asarray(year), np.asarray(month)
        key = season_of(year, month) if self.by == "season" else year
        return (key >= self.first) & (key <= self.last)

    def seasons(self, season) -> np.ndarray:
        season = np.asarray(season)
        if self.by == "season":
            return (season >= self.first) & (season <= self.last)
        return (season >= self.first) & (season + 1 <= self.last)

    @property
    def label(self) -> str:
        if self.by == "season":
            return f"seasons {season_label(self.first)} to {season_label(self.last)}"
        return f"{self.first}-{self.last}"


def as_base(b) -> Base:
    return b if isinstance(b, Base) else Base(int(b[0]), int(b[1]))


BASE = Base(config.BASE_FIRST_YEAR, config.BASE_LAST_YEAR)


# --- periods and seasons ------------------------------------------------------

def season_of(year, month):
    """Start year of the October-April season a month belongs to."""
    year, month = np.asarray(year), np.asarray(month)
    return np.where(month >= 10, year, year - 1)


def season_label(start_year: int) -> str:
    return f"{start_year}-{(start_year + 1) % 100:02d}"


def month_end(y: int, m: int) -> date:
    return date(y, m, calendar.monthrange(y, m)[1])


def split_period(df: pd.DataFrame, parts: int) -> pd.DataFrame:
    """Add year, month (and sub-period k) columns from a 'YYYY-MM[-K]' period."""
    p = df["period"].astype(str).str.split("-", expand=True).astype(int)
    df = df.copy()
    df["year"], df["month"] = p[0].to_numpy(), p[1].to_numpy()
    if parts == 3:
        df["k"] = p[2].to_numpy()
    return df


def dekad_bounds(y: int, m: int, k: int) -> tuple[date, date]:
    start = date(y, m, 10 * (k - 1) + 1)
    end = date(y, m, 10 * k) if k < 3 else month_end(y, m)
    return start, end


def pentad_bounds(y: int, m: int, k: int) -> tuple[date, date]:
    start = date(y, m, 5 * (k - 1) + 1)
    end = date(y, m, 5 * k) if k < 6 else month_end(y, m)
    return start, end


def in_base(years, base_years) -> np.ndarray:
    """Calendar-year membership (kept for callers passing plain years)."""
    years = np.asarray(years)
    return (years >= base_years[0]) & (years <= base_years[1])


# --- monthly: observed deficit total, percentiles, SPI-3, deficit duration ----

def observed_totals(monthly: pd.DataFrame, value: str = config.INDICATOR_SERIES) -> pd.DataFrame:
    """Observed deficit total for every rainy-season month (Section 3).

    December to April: sum of the month and the two before it.
    October and November: season-to-date total from 1 October.
    Totals that need a missing month are NaN.
    """
    df = monthly[["district_id", "period", value]].copy()
    df["date"] = pd.to_datetime(df["period"].astype(str) + "-01")
    wide = df.pivot(index="date", columns="district_id", values=value).asfreq("MS")
    roll3 = wide.rolling(3, min_periods=3).sum()
    nov_std = wide + wide.shift(1)  # October + November
    m = wide.index.month
    obs = roll3.copy()
    obs.loc[m == 10] = wide.loc[m == 10]
    obs.loc[m == 11] = nov_std.loc[m == 11]
    out = obs.stack(future_stack=True).rename("obs_total_mm").reset_index()
    out = out.merge(wide.stack(future_stack=True).rename("monthly_mm").reset_index(),
                    on=["date", "district_id"])
    out["year"], out["month"] = out["date"].dt.year, out["date"].dt.month
    out = out[out["month"].isin(RAINY)].copy()
    out["window"] = np.where(out["month"].isin([10, 11]), "season-to-date", "3-month")
    out["season"] = season_of(out["year"], out["month"])
    out["period"] = out["date"].dt.strftime("%Y-%m")
    return out.drop(columns="date").sort_values(["district_id", "year", "month"]).reset_index(drop=True)


def percentile_rank(base_sorted: np.ndarray, x: np.ndarray) -> np.ndarray:
    """100 x (number of base values below x + half the number equal to x) / n."""
    n = len(base_sorted)
    if n == 0:
        return np.full(len(x), np.nan)
    less = np.searchsorted(base_sorted, x, side="left")
    leq = np.searchsorted(base_sorted, x, side="right")
    r = 100.0 * (less + 0.5 * (leq - less)) / n
    return np.where(np.isnan(x), np.nan, r)


def spi(base: np.ndarray, x: np.ndarray, max_zero_share: float = config.SPI_MAX_ZERO_SHARE,
        min_nonzero: int = config.SPI_MIN_NONZERO) -> tuple[np.ndarray, str]:
    """SPI from a gamma fit to the non-zero base totals, mixed with the zero share.

    H(x) = q + (1 - q) G(x); SPI = Phi^-1(H). Returns (values, reason) where
    reason is '' or why SPI was not reported.
    """
    base = base[~np.isnan(base)]
    if len(base) == 0:
        return np.full(len(x), np.nan), "no base data"
    q = float(np.mean(base <= 0))
    if q > max_zero_share:
        return np.full(len(x), np.nan), "too many zero totals"
    nonzero = base[base > 0]
    if len(nonzero) < min_nonzero:
        return np.full(len(x), np.nan), "too few non-zero totals"
    if np.ptp(nonzero) == 0:
        return np.full(len(x), np.nan), "all base totals equal"
    try:
        a, _, scale = stats.gamma.fit(nonzero, floc=0)
    except (ValueError, RuntimeError) as e:
        return np.full(len(x), np.nan), f"gamma fit failed ({e})"
    if not (np.isfinite(a) and np.isfinite(scale) and a > 0 and scale > 0):
        return np.full(len(x), np.nan), "gamma fit failed"
    h = q + (1 - q) * stats.gamma.cdf(np.maximum(x, 0), a, loc=0, scale=scale)
    h = np.clip(h, 1e-6, 1 - 1e-6)  # SPI of about -4.75 to 4.75
    return np.where(np.isnan(x), np.nan, stats.norm.ppf(h)), ""


def monthly_indicators(monthly: pd.DataFrame, base_years=BASE,
                       value: str = config.INDICATOR_SERIES) -> tuple[pd.DataFrame, dict]:
    """Observed totals with P20 threshold, percentile rank, SPI-3 and deficit duration."""
    base_years = as_base(base_years)
    obs = observed_totals(monthly, value)
    obs["base"] = base_years.months(obs["year"], obs["month"])
    pieces, limits = [], {"zero_threshold_district_months": 0, "spi_not_reported": 0}
    for (_, month), g in obs.groupby(["district_id", "month"], sort=False):
        g = g.copy()
        base = np.sort(g.loc[g["base"], "obs_total_mm"].dropna().to_numpy())
        x = g["obs_total_mm"].to_numpy(dtype=float)
        p20 = float(np.percentile(base, config.DEFICIT_PERCENTILE)) if len(base) else np.nan
        g["p20_mm"] = p20
        g["p10_mm"] = float(np.percentile(base, 10)) if len(base) else np.nan
        g["below_p10"] = (x < g["p10_mm"].iat[0]) & ~np.isnan(x)
        g["n_base"] = len(base)
        g["zero_threshold"] = bool(p20 == 0)
        limits["zero_threshold_district_months"] += int(p20 == 0)
        g["percentile_rank"] = percentile_rank(base, x)
        g["below_p20"] = (x < p20) & ~np.isnan(x)
        if month in (12, 1, 2, 3, 4):
            v, reason = spi(base, x)
            if reason:
                limits["spi_not_reported"] += 1
                log.info("SPI-3 not reported for %s month %d: %s", g["district_id"].iat[0], month, reason)
            g["spi3"] = v
        else:
            g["spi3"] = np.nan  # Oct and Nov: season-to-date windows, no SPI-3
        pieces.append(g)
    out = pd.concat(pieces).sort_values(["district_id", "year", "month"]).reset_index(drop=True)
    out["deficit_duration_months"] = deficit_duration(out)
    return out.drop(columns="base"), limits


def deficit_duration(df: pd.DataFrame) -> np.ndarray:
    """Consecutive months below P20 up to and including each month, within a season.

    df must be sorted by district and date. The count restarts each October.
    """
    below = df["below_p20"].astype(int)
    key = df["district_id"].astype(str) + "|" + df["season"].astype(str)
    # a new run starts whenever 'below' is 0; count 1s since the last 0 within the key
    breaks = (below == 0).groupby(key).cumsum()
    return below.groupby([key, breaks]).cumsum().to_numpy()


# --- dekadal deficit ------------------------------------------------------------

def dekad_indicators(dekads: pd.DataFrame, base_years=BASE,
                     value: str = config.INDICATOR_SERIES,
                     min_median: float = config.DEKAD_MIN_MEDIAN_MM) -> tuple[pd.DataFrame, dict]:
    d = split_period(dekads[["district_id", "period", value]], 3)
    d = d[d["month"].isin(RAINY)].rename(columns={value: "rain_mm"})
    base = d[as_base(base_years).months(d["year"], d["month"])]
    med = base.groupby(["district_id", "month", "k"])["rain_mm"].median().rename("median_mm")
    d = d.join(med, on=["district_id", "month", "k"])
    d["low_climatology"] = d["median_mm"] < min_median
    d["pct_of_median"] = np.where(d["low_climatology"], np.nan, 100.0 * d["rain_mm"] / d["median_mm"])
    d["diff_from_median_mm"] = d["rain_mm"] - d["median_mm"]
    d["season"] = season_of(d["year"], d["month"])
    limits = {"low_climatology_district_dekads": int(
        d.drop_duplicates(["district_id", "month", "k"])["low_climatology"].sum())}
    cols = ["district_id", "period", "season", "rain_mm", "median_mm", "pct_of_median",
            "diff_from_median_mm", "low_climatology"]
    return d.sort_values(["district_id", "year", "month", "k"])[cols].reset_index(drop=True), limits


# --- onset ----------------------------------------------------------------------

def season_dekads(d: pd.DataFrame, season: int) -> list[tuple[date, date, float]]:
    """(start, end, mm) for 1 October to the 2nd dekad of February, in order.

    d maps (year, month, k) to mm for one district. Missing dekads are NaN.
    """
    out = []
    for y, m in [(season, 10), (season, 11), (season, 12), (season + 1, 1), (season + 1, 2)]:
        for k in (1, 2, 3):
            if m == 2 and k == 3:
                break
            s, e = dekad_bounds(y, m, k)
            out.append((s, e, float(d.get((y, m, k), np.nan))))
    return out


N_CANDIDATES = 12  # October to January, three dekads each


def onset_as_of(dk: list[tuple[date, date, float]], asof: date,
                onset_mm: float = config.ONSET_DEKAD_MM,
                follow_mm: float = config.ONSET_FOLLOW_MM) -> tuple[str, date | None, date | None]:
    """Onset status using only dekads that ended on or before `asof`.

    Returns (status, onset_date, confirmed_date). status is one of:
      'confirmed'    onset dekad and its two follow-up dekads are complete
      'provisional'  a dekad reached the onset amount; follow-up not complete yet
      'not yet'      no onset so far, candidates remain
      'no onset'     no candidate up to the end of January was confirmed
      'missing data' a needed dekad has no data
    """
    for i in range(N_CANDIDATES):
        start, end, v = dk[i]
        if end > asof:
            return "not yet", None, None
        if np.isnan(v):
            return "missing data", None, None
        if v < onset_mm:
            continue
        f1, f2 = dk[i + 1], dk[i + 2]
        if f2[1] > asof:
            return "provisional", start, None
        if np.isnan(f1[2]) or np.isnan(f2[2]):
            return "missing data", None, None
        if f1[2] + f2[2] >= follow_mm:
            return "confirmed", start, f2[1]
    return "no onset", None, None


def onset_table(dekads: pd.DataFrame, value: str = config.INDICATOR_SERIES,
                base_years=BASE) -> pd.DataFrame:
    """Final onset per district and season, with the base-period median and delay."""
    d = split_period(dekads[["district_id", "period", value]], 3)
    ly, lm = (int(v) for v in d.sort_values(["year", "month", "k"])[["year", "month"]].iloc[-1])
    data_end = month_end(ly, lm)  # a season still in progress is reported as of this date
    rows = []
    for did, g in d.groupby("district_id"):
        series = as_dict(g, value)
        for s in range(int(g["year"].min()) - 1, ly + 1):
            if date(s, 10, 1) > data_end:
                break
            dk = season_dekads(series, s)
            status, onset, confirmed = onset_as_of(dk, data_end)
            rows.append({"district_id": did, "season": s, "status": status,
                         "onset_date": onset, "confirmed_date": confirmed,
                         "onset_doy": (onset - date(s, 10, 1)).days if onset else np.nan})
    t = pd.DataFrame(rows)
    t = t[t["status"] != "missing data"].copy()
    med = median_onset(t, base_years)
    t = t.join(med, on="district_id")
    t["onset_delay_days"] = t["onset_doy"] - t["median_onset_doy"]
    t["season_label"] = t["season"].map(season_label)
    return t.reset_index(drop=True)


def as_dict(g: pd.DataFrame, value: str) -> dict:
    """{(year, month, k): mm} for one district's dekads or pentads."""
    return dict(zip(zip(g["year"], g["month"], g["k"]), g[value].astype(float)))


def median_onset(onsets: pd.DataFrame, base_years=BASE) -> pd.Series:
    """Median onset (days after 1 October) over base seasons; 'no onset' counts as latest.

    A season is in the base period when both its years are (e.g. 1991-92 to
    2019-20 for 1991-2020). NaN if more than half the base seasons had no onset.
    """
    b = onsets[as_base(base_years).seasons(onsets["season"])
               & onsets["status"].isin(["confirmed", "no onset"])]
    doy = np.where(b["status"] == "confirmed", b["onset_doy"], np.inf)
    med = pd.Series(doy, index=b["district_id"]).groupby(level=0).median()
    return med.replace(np.inf, np.nan).rename("median_onset_doy")


# --- dry spells from pentads ------------------------------------------------------

def dry_spells(pentads: list[tuple[date, date, float]], dry_mm: float = config.DRY_PENTAD_MM
               ) -> tuple[float, float]:
    """(longest, current) run of dry pentads in days. NaN if any value is missing."""
    longest = current = 0
    for s, e, v in pentads:
        if np.isnan(v):
            return np.nan, np.nan
        if v < dry_mm:
            current += (e - s).days + 1
            longest = max(longest, current)
        else:
            current = 0
    return float(longest), float(current)


def add_onset_and_dry_spells(mi: pd.DataFrame, dekads: pd.DataFrame, pentads: pd.DataFrame,
                             median: pd.Series, value: str = config.INDICATOR_SERIES) -> pd.DataFrame:
    """Onset status, onset delay and dry spells as known at the end of each month."""
    d = split_period(dekads[["district_id", "period", value]], 3)
    p = split_period(pentads[["district_id", "period", value]], 3)
    dseries = {k: as_dict(g, value) for k, g in d.groupby("district_id")}
    pseries = {k: as_dict(g, value) for k, g in p.groupby("district_id")}
    status, onset_dates, delay, longest, current, decfeb = [], [], [], [], [], []
    cache = {}
    for did, season, y, m in zip(mi["district_id"], mi["season"], mi["year"], mi["month"]):
        asof = month_end(int(y), int(m))
        key = (did, season)
        if key not in cache:
            cache[key] = season_dekads(dseries[did], int(season)) if did in dseries else None
        dk = cache[key]
        st, od, _ = onset_as_of(dk, asof) if dk is not None else ("missing data", None, None)
        oct1 = date(int(season), 10, 1)
        med = median.get(did, np.nan)
        if st == "confirmed":
            dl = (od - oct1).days - med
        elif st in ("provisional", "not yet", "no onset"):
            dl = max(0.0, (asof - oct1).days - med) if not np.isnan(med) else np.nan
        else:
            dl = np.nan
        lo = cu = df = np.nan
        if st == "confirmed" and did in pseries:
            ps = []
            for yy, mm in [(int(season), 10), (int(season), 11), (int(season), 12),
                           (int(season) + 1, 1), (int(season) + 1, 2), (int(season) + 1, 3),
                           (int(season) + 1, 4)]:
                for k in range(1, 7):
                    s, e = pentad_bounds(yy, mm, k)
                    if s >= od and e <= asof:
                        ps.append((s, e, float(pseries[did].get((yy, mm, k), np.nan))))
            lo, cu = dry_spells(ps)
            # Warning level (Section 7): longest spell within December-February
            dec1 = date(int(season), 12, 1)
            df_ps = [t for t in ps if t[0] >= dec1 and t[0].month in (12, 1, 2)]
            df = dry_spells(df_ps)[0] if df_ps else (np.nan if asof < dec1 else 0.0)
        status.append(st)
        onset_dates.append(od if st == "confirmed" else None)
        delay.append(dl)
        longest.append(lo)
        current.append(cu)
        decfeb.append(df)
    mi = mi.copy()
    mi["onset_status"] = status
    mi["onset_date"] = onset_dates
    mi["onset_delay_days"] = delay
    mi["dry_spell_days"] = longest
    mi["current_dry_run_days"] = current
    mi["dry_spell_decfeb_days"] = decfeb
    return mi


# --- command ----------------------------------------------------------------------

def build(monthly: pd.DataFrame, dekads: pd.DataFrame, pentads: pd.DataFrame,
          base_years=BASE, value: str = config.INDICATOR_SERIES
          ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    """All indicators from one rainfall series (value): the agricultural series by
    default, or rain_area_mm for the pasture and water indicators (Section 3)."""
    base_years = as_base(base_years)
    mi, limits = monthly_indicators(monthly, base_years, value)
    di, dlim = dekad_indicators(dekads, base_years, value)
    onsets = onset_table(dekads, value, base_years=base_years)
    mi = add_onset_and_dry_spells(mi, dekads, pentads, onsets.drop_duplicates("district_id")
                                  .set_index("district_id")["median_onset_doy"], value)
    mi["season_label"] = mi["season"].map(season_label)
    mi["base_period"] = base_years.label
    limits.update(dlim)
    limits["no_onset_seasons"] = int((onsets["status"] == "no onset").sum())
    limits["districts_without_typical_onset"] = int(
        onsets.drop_duplicates("district_id")["median_onset_doy"].isna().sum())
    return mi, di, onsets, limits


MONTHLY_COLS = ["district_id", "period", "season_label", "year", "month", "monthly_mm", "window",
                "obs_total_mm", "p20_mm", "n_base", "percentile_rank", "below_p20", "zero_threshold",
                "spi3", "deficit_duration_months", "onset_status", "onset_date", "onset_delay_days",
                "dry_spell_days", "current_dry_run_days", "base_period",
                "p10_mm", "below_p10", "dry_spell_decfeb_days", "data_version"]
ONSET_COLS = ["district_id", "season_label", "status", "onset_date", "confirmed_date", "onset_doy",
              "median_onset_doy", "onset_delay_days"]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    P = config.PROCESSED
    monthly, dekads, pentads = current.load(P)
    mi, di, onsets, limits = build(monthly, dekads, pentads)
    mi["data_version"] = current.monthly_versions(mi, monthly, dekads, pentads)
    di["data_version"] = current.dekad_versions(di, dekads)
    n_pre = int((mi["data_version"] == "preliminary").sum())
    if n_pre:
        last = mi.loc[mi["data_version"] == "preliminary", "period"].max()
        log.info("%d district-months use Preliminary data (latest month %s)", n_pre, last)
    mi[MONTHLY_COLS].to_csv(P / "indicators_monthly.csv", index=False, float_format="%.4f")
    di.to_csv(P / "indicators_dekad.csv", index=False, float_format="%.4f")
    onsets[ONSET_COLS].to_csv(P / "onset_seasons.csv", index=False, float_format="%.1f")
    pd.Series(limits, name="count").rename_axis("limit").to_csv(P / "indicator_limits.csv")
    log.info("wrote indicators_monthly.csv (%d rows), indicators_dekad.csv (%d rows), "
             "onset_seasons.csv (%d rows)", len(mi), len(di), len(onsets))
    for k, v in limits.items():
        log.info("limit check: %s = %d", k, v)

    # Pasture and water (Section 1): the same indicators from whole-district rainfall
    ma, da, _, _ = build(monthly, dekads, pentads, value=config.AREA_SERIES)
    ma["data_version"] = current.monthly_versions(ma, monthly, dekads, pentads)
    ma[MONTHLY_COLS].to_csv(P / "indicators_monthly_area.csv", index=False, float_format="%.4f")
    log.info("wrote indicators_monthly_area.csv (%d rows): whole-district rainfall, for pasture "
             "and water", len(ma))


if __name__ == "__main__":
    main()
