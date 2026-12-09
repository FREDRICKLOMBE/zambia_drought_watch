"""The 0.05-degree CHIRPS grid over Zambia, and how cells overlap districts."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import shapely
from affine import Affine

from . import config


@dataclass(frozen=True)
class Grid:
    """A north-up lat/lon grid. Row 0 is the northern edge."""

    west: float
    north: float
    res: float
    width: int
    height: int

    @classmethod
    def from_bbox(cls, bbox=config.ZAMBIA_BBOX, res: float = config.GRID_RES) -> "Grid":
        west, south, east, north = bbox
        for v in bbox:
            if abs(v / res - round(v / res)) > 1e-9:
                raise ValueError(f"bbox edge {v} is not on the {res}-degree grid")
        return cls(west, north, res, round((east - west) / res), round((north - south) / res))

    @property
    def transform(self) -> Affine:
        return Affine(self.res, 0.0, self.west, 0.0, -self.res, self.north)

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        return (self.west, self.north - self.height * self.res,
                self.west + self.width * self.res, self.north)

    def cell_center_lat(self, rows: np.ndarray) -> np.ndarray:
        return self.north - (np.asarray(rows) + 0.5) * self.res

    def cell_boxes(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """All cells as shapely boxes, with their row and column indices."""
        rows, cols = np.meshgrid(np.arange(self.height), np.arange(self.width), indexing="ij")
        rows, cols = rows.ravel(), cols.ravel()
        x0 = self.west + cols * self.res
        y1 = self.north - rows * self.res
        boxes = shapely.box(x0, y1 - self.res, x0 + self.res, y1)
        return boxes, rows, cols

    def offset_of(self, transform: Affine, size_tol: float = 1e-6,
                  pos_tol: float = 1e-3) -> tuple[int, int]:
        """(row, col) in this grid of another raster's top-left cell.

        Raises if the other raster's cells are not the same size or not aligned,
        because the pipeline never resamples rainfall. size_tol is in degrees.
        pos_tol is in cells (1e-3 cell is about 5 m): it absorbs the rounding of
        cell sizes stored in single precision, as CHIRPS does, while a real
        shift such as half a cell is still caught.
        """
        if abs(transform.a - self.res) > size_tol or abs(-transform.e - self.res) > size_tol:
            raise ValueError(f"cell size {transform.a}, {transform.e} does not match {self.res}")
        col = (transform.c - self.west) / self.res
        row = (self.north - transform.f) / self.res
        if abs(col - round(col)) > pos_tol or abs(row - round(row)) > pos_tol:
            raise ValueError(
                f"raster is not aligned with the {self.res}-degree grid "
                f"(offset {col:.6f} columns, {row:.6f} rows)")
        return round(row), round(col)


def coverage_fractions(grid: Grid, geom) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Rows, cols and the fraction of each cell's area inside geom (lat/lon).

    Cells wholly inside get 1.0; cells on the boundary get their exact
    intersection share. Fractions are ratios of degree areas within one cell,
    so latitude does not distort them.
    """
    boxes, rows, cols = grid.cell_boxes()
    tree = shapely.STRtree(boxes)
    idx = tree.query(geom, predicate="intersects")
    if idx.size == 0:
        return idx, idx, np.zeros(0)
    cand = boxes[idx]
    shapely.prepare(geom)
    inside = shapely.contains_properly(geom, cand)
    frac = np.ones(idx.size)
    edge = ~inside
    if edge.any():
        frac[edge] = shapely.area(shapely.intersection(cand[edge], geom)) / (grid.res * grid.res)
    keep = frac > 1e-9
    return rows[idx][keep], cols[idx][keep], np.clip(frac[keep], 0.0, 1.0)


def area_factor(lat_deg: np.ndarray) -> np.ndarray:
    """Relative ground area of a lat/lon cell: proportional to cos(latitude)."""
    return np.cos(np.deg2rad(lat_deg))


def worldcover_tiles(bbox=config.ZAMBIA_BBOX) -> list[str]:
    """WorldCover 3x3-degree tile names covering bbox (named by lower-left corner)."""
    west, south, east, north = bbox
    names = []
    for lat in range(math.floor(south / 3) * 3, math.ceil(north / 3) * 3, 3):
        for lon in range(math.floor(west / 3) * 3, math.ceil(east / 3) * 3, 3):
            ns = "N" if lat >= 0 else "S"
            ew = "E" if lon >= 0 else "W"
            names.append(f"{ns}{abs(lat):02d}{ew}{abs(lon):03d}")
    return names
