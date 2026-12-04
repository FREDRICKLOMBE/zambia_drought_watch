"""District and province boundaries (methodology Section 1)."""

from __future__ import annotations

import logging

import geopandas as gpd
import requests

from . import config
from .manifest import USER_AGENT, fetch, record

log = logging.getLogger(__name__)

BOUNDARY_DIR = config.RAW / "boundaries"
DISTRICTS_OUT = config.PROCESSED / "districts.geojson"


def download(level: str) -> gpd.GeoDataFrame:
    """Download a geoBoundaries gbOpen level (ADM1 or ADM2) for Zambia."""
    api = config.GEOBOUNDARIES_API.format(level=level)
    meta = requests.get(api, timeout=60, headers={"User-Agent": USER_AGENT}).json()
    url = meta["gjDownloadURL"]
    dest = BOUNDARY_DIR / f"geoBoundaries-ZMB-{level}.geojson"
    fetch(url, dest)
    note = (f"boundaryID={meta.get('boundaryID')}; source={meta.get('boundarySource')}; "
            f"license={meta.get('boundaryLicense')}; buildDate={meta.get('buildDate')}")
    record(f"geoBoundaries {level}", url, dest, note)
    return gpd.read_file(dest)


def assign_provinces(districts: gpd.GeoDataFrame,
                     provinces: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Give each district the province that contains its representative point.

    A representative point is always inside its polygon (a centroid may not be),
    so concave districts are placed correctly. ADM1 comes from a different source
    than ADM2, so the share of each district's area inside its province is also
    returned as province_overlap for checking.
    """
    d = districts.to_crs(4326).copy()
    p = provinces.to_crs(4326)[["shapeName", "geometry"]].rename(
        columns={"shapeName": "province"})
    pts = gpd.GeoDataFrame(d[["shapeID"]], geometry=d.representative_point(), crs=4326)
    joined = gpd.sjoin(pts, p, how="left", predicate="within")
    joined = joined[~joined.index.duplicated(keep="first")]
    missing = joined["province"].isna()
    if missing.any():
        # Edge mismatch between the two sources: fall back to the nearest province.
        near = gpd.sjoin_nearest(pts[missing].to_crs(3857), p.to_crs(3857), how="left")
        near = near[~near.index.duplicated(keep="first")]
        joined.loc[missing, "province"] = near["province"]
        log.warning("%d districts placed by nearest province: %s", int(missing.sum()),
                    ", ".join(d.loc[missing, "shapeName"]))
    d["province"] = joined["province"].values

    # Overlap check in an equal-area projection (Africa Albers Equal Area Conic).
    aea = "+proj=aea +lat_1=20 +lat_2=-23 +lat_0=0 +lon_0=25 +datum=WGS84 +units=m"
    da = d.to_crs(aea)
    pa = p.set_index("province").to_crs(aea)
    overlap = []
    for geom, prov in zip(da.geometry, d["province"]):
        inter = geom.intersection(pa.loc[prov, "geometry"]).area
        overlap.append(inter / geom.area if geom.area else 0.0)
    d["province_overlap"] = overlap
    return d


def validate(d: gpd.GeoDataFrame) -> None:
    """Fail loudly if the counts in methodology Section 1 do not hold."""
    n_d = d["district_id"].nunique()
    n_p = d["province"].nunique()
    problems = []
    if len(d) != config.EXPECTED_DISTRICTS or n_d != config.EXPECTED_DISTRICTS:
        problems.append(f"expected {config.EXPECTED_DISTRICTS} districts, got {len(d)} rows / {n_d} ids")
    if n_p != config.EXPECTED_PROVINCES:
        problems.append(f"expected {config.EXPECTED_PROVINCES} provinces, got {n_p}")
    if d["province"].isna().any():
        problems.append("some districts have no province")
    if not d.geometry.is_valid.all():
        problems.append("invalid district geometries remain after repair")
    if problems:
        raise ValueError("; ".join(problems))
    low = d[d["province_overlap"] < 0.9]
    if len(low):
        log.warning("districts with < 90%% of area inside their province: %s",
                    ", ".join(f"{n} ({o:.0%})" for n, o in zip(low["district_name"], low["province_overlap"])))


def build(adm2: gpd.GeoDataFrame, adm1: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    adm2 = adm2.copy()
    adm2["geometry"] = adm2.geometry.make_valid()
    d = assign_provinces(adm2, adm1)
    d = d.rename(columns={"shapeID": "district_id", "shapeName": "district_name"})
    d = d[["district_id", "district_name", "province", "province_overlap", "geometry"]]
    d = d.sort_values(["province", "district_name"]).reset_index(drop=True)
    validate(d)
    return d


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    adm2 = download("ADM2")
    adm1 = download("ADM1")
    d = build(adm2, adm1)
    DISTRICTS_OUT.parent.mkdir(parents=True, exist_ok=True)
    d.to_file(DISTRICTS_OUT, driver="GeoJSON")
    log.info("wrote %s: %d districts in %d provinces", DISTRICTS_OUT, len(d), d["province"].nunique())


if __name__ == "__main__":
    main()
