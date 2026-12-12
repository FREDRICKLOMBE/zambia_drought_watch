"""Download the monthly Niño 3.4 index (methodology Section 5, optional extension).

Source: NOAA Climate Prediction Center, ERSSTv6 Niño 3.4, file
detrend.nino34.ascii.txt (columns YR MON TOTAL ClimAdjust ANOM). Only TOTAL,
the monthly mean sea surface temperature in deg C, is kept. The ready-made ANOM
column uses base periods centred on each year, which include later years, so
the backtest computes its own anomalies from training seasons only.

Usage:
  python -m zdw.enso      # -> data/processed/nino34_monthly.csv
"""

from __future__ import annotations

import logging

import pandas as pd

from . import config
from .manifest import fetch, record

log = logging.getLogger(__name__)
RAW = config.RAW / "enso" / "detrend.nino34.ascii.txt"
OUT = config.PROCESSED / "nino34_monthly.csv"


def parse(text: str) -> pd.DataFrame:
    """Year, month and Niño 3.4 SST (deg C) from the CPC text file."""
    rows = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 3 or not parts[0].isdigit():
            continue  # header or blank line
        rows.append((int(parts[0]), int(parts[1]), float(parts[2])))
    df = pd.DataFrame(rows, columns=["year", "month", "nino34_c"])
    if df.empty:
        raise ValueError("no Niño 3.4 values found: has the file format changed?")
    if df.duplicated(["year", "month"]).any():
        raise ValueError("duplicate months in the Niño 3.4 file")
    if not df["nino34_c"].between(20, 32).all():
        raise ValueError("Niño 3.4 values outside 20-32 deg C: has the file format changed?")
    return df.sort_values(["year", "month"]).reset_index(drop=True)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    fetch(config.NINO34_URL, RAW)
    record("NOAA CPC Niño 3.4 (ERSSTv6)", config.NINO34_URL, RAW)
    df = parse(RAW.read_text(encoding="utf-8"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    last = df.iloc[-1]
    log.info("wrote %s: %d months, %d-%02d to %d-%02d", OUT, len(df), df["year"].iat[0],
             df["month"].iat[0], int(last["year"]), int(last["month"]))


if __name__ == "__main__":
    main()
