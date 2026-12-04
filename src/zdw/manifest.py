"""Download helper that records every file's source and access date.

The CHIRPS citation asks for the access date, and Preliminary files are revised,
so every download is logged to data/download_manifest.csv (committed to Git).
"""

from __future__ import annotations

import csv
import hashlib
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from . import config

FIELDS = ["accessed_utc", "dataset", "url", "local_path", "bytes", "sha256", "note"]
USER_AGENT = "zambia-drought-watch (https://github.com/FREDRICKLOMBE/zambia_drought_watch)"


class NotFound(Exception):
    """The server answered 404: the file does not exist (yet)."""


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def record(dataset: str, url: str, local_path: Path | None, note: str = "",
           manifest: Path = config.MANIFEST) -> None:
    manifest.parent.mkdir(parents=True, exist_ok=True)
    new = not manifest.exists()
    row = {
        "accessed_utc": utc_now(),
        "dataset": dataset,
        "url": url,
        "local_path": str(local_path.relative_to(config.ROOT)) if local_path else "",
        "bytes": local_path.stat().st_size if local_path and local_path.exists() else "",
        "sha256": sha256(local_path) if local_path and local_path.exists() else "",
        "note": note,
    }
    with open(manifest, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)


def fetch(url: str, dest: Path, retries: int = 3, pause: float = 0.5,
          session: requests.Session | None = None) -> Path:
    """Download url to dest atomically. Raises NotFound on 404."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    s = session or requests.Session()
    tmp = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(1, retries + 1):
        try:
            with s.get(url, stream=True, timeout=120,
                       headers={"User-Agent": USER_AGENT}) as r:
                if r.status_code == 404:
                    raise NotFound(url)
                r.raise_for_status()
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
            tmp.replace(dest)
            time.sleep(pause)  # be polite to the data servers
            return dest
        except NotFound:
            raise
        except requests.RequestException:
            tmp.unlink(missing_ok=True)
            if attempt == retries:
                raise
            time.sleep(5 * attempt)
    raise RuntimeError("unreachable")
