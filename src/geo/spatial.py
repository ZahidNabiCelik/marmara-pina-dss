"""Geospatial distance, local metric projection, and Shapely geometry helpers.

Uses Haversine great-circle distances and a Sea of Marmara local tangent-plane
projection to avoid heavy native GDAL/pyproj dependencies on Streamlit Cloud.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
from shapely import transform as shapely_transform
from shapely.geometry import Point, Polygon, shape
from shapely.geometry.base import BaseGeometry

from src.config import SCIENTIFIC_CONSTANTS

EARTH_RADIUS_M: float = 6_371_000.0
METERS_PER_DEG_LAT: float = 111_132.0
METERS_PER_DEG_LON_AT_EQUATOR: float = 111_320.0


def haversine_distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle Haversine distance in meters between two WGS84 points."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    return 2.0 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))


def haversine_distance_matrix(coords_a: np.ndarray, coords_b: np.ndarray) -> np.ndarray:
    """Compute pairwise Haversine distances (meters) for (N, 2) x (M, 2) [lat, lon] arrays."""
    arr_a = np.asarray(coords_a, dtype=float)
    arr_b = np.asarray(coords_b, dtype=float)

    if arr_a.ndim != 2 or arr_a.shape[1] != 2:
        raise ValueError("coords_a must have shape (N, 2) with [latitude, longitude] columns.")
    if arr_b.ndim != 2 or arr_b.shape[1] != 2:
        raise ValueError("coords_b must have shape (M, 2) with [latitude, longitude] columns.")

    if arr_a.shape[0] == 0 or arr_b.shape[0] == 0:
        return np.empty((arr_a.shape[0], arr_b.shape[0]), dtype=np.float64)

    lat_a = np.radians(arr_a[:, 0])[:, np.newaxis]
    lon_a = np.radians(arr_a[:, 1])[:, np.newaxis]
    lat_b = np.radians(arr_b[:, 0])[np.newaxis, :]
    lon_b = np.radians(arr_b[:, 1])[np.newaxis, :]

    d_lat = lat_b - lat_a
    d_lon = lon_b - lon_a

    a = np.sin(d_lat / 2.0) ** 2 + np.cos(lat_a) * np.cos(lat_b) * (np.sin(d_lon / 2.0) ** 2)
    a = np.clip(a, 0.0, 1.0)
    return 2.0 * EARTH_RADIUS_M * np.arcsin(np.sqrt(a))


def wgs84_to_local_meters(
    lon: float,
    lat: float,
    ref_lon: float = SCIENTIFIC_CONSTANTS.marmara_ref_lon,
    ref_lat: float = SCIENTIFIC_CONSTANTS.marmara_ref_lat,
) -> tuple[float, float]:
    """Project a WGS84 (lon, lat) coordinate into local tangent-plane meters (x, y)."""
    meters_per_deg_lon = METERS_PER_DEG_LON_AT_EQUATOR * math.cos(math.radians(ref_lat))
    x_m = (lon - ref_lon) * meters_per_deg_lon
    y_m = (lat - ref_lat) * METERS_PER_DEG_LAT
    return float(x_m), float(y_m)


def local_meters_to_wgs84(
    x_m: float,
    y_m: float,
    ref_lon: float = SCIENTIFIC_CONSTANTS.marmara_ref_lon,
    ref_lat: float = SCIENTIFIC_CONSTANTS.marmara_ref_lat,
) -> tuple[float, float]:
    """Inverse-project local tangent-plane meters (x, y) back to WGS84 (lon, lat)."""
    meters_per_deg_lon = METERS_PER_DEG_LON_AT_EQUATOR * math.cos(math.radians(ref_lat))
    lon = ref_lon + x_m / meters_per_deg_lon
    lat = ref_lat + y_m / METERS_PER_DEG_LAT
    return float(lon), float(lat)


def project_geometry_to_meters(
    geom: BaseGeometry,
    ref_lat: float | None = None,
    ref_lon: float | None = None,
) -> BaseGeometry:
    """Project a Shapely WGS84 geometry into local tangent-plane meters."""
    if geom.is_empty:
        return geom
    centroid = geom.centroid
    origin_lon = float(centroid.x) if ref_lon is None else float(ref_lon)
    origin_lat = float(centroid.y) if ref_lat is None else float(ref_lat)
    meters_per_deg_lon = METERS_PER_DEG_LON_AT_EQUATOR * math.cos(math.radians(origin_lat))

    def _to_m(coords: np.ndarray) -> np.ndarray:
        out = np.empty_like(coords, dtype=float)
        out[:, 0] = (coords[:, 0] - origin_lon) * meters_per_deg_lon
        out[:, 1] = (coords[:, 1] - origin_lat) * METERS_PER_DEG_LAT
        return out

    return shapely_transform(geom, _to_m)


def polygon_area_m2(geojson_or_geom: dict[str, Any] | BaseGeometry) -> float:
    """Calculate the planar area in square meters of a GeoJSON feature/geometry or Shapely shape."""
    if isinstance(geojson_or_geom, BaseGeometry):
        geom = geojson_or_geom
    elif isinstance(geojson_or_geom, dict):
        raw_geom = geojson_or_geom.get("geometry", geojson_or_geom)
        geom = shape(raw_geom)
    else:
        raise TypeError("geojson_or_geom must be a Shapely geometry or GeoJSON dict.")

    projected = project_geometry_to_meters(geom)
    return float(projected.area)


def point_buffer_wgs84(
    lat: float,
    lon: float,
    radius_m: float,
    quad_segs: int = 32,
) -> Polygon:
    """Create a WGS84 Shapely Polygon approximating a circle of radius_m around (lat, lon)."""
    if radius_m <= 0.0:
        raise ValueError("radius_m must be positive.")

    metric_circle = Point(0.0, 0.0).buffer(radius_m, quad_segs=quad_segs)
    meters_per_deg_lon = METERS_PER_DEG_LON_AT_EQUATOR * math.cos(math.radians(lat))

    def _to_wgs(coords: np.ndarray) -> np.ndarray:
        out = np.empty_like(coords, dtype=float)
        out[:, 0] = lon + coords[:, 0] / meters_per_deg_lon
        out[:, 1] = lat + coords[:, 1] / METERS_PER_DEG_LAT
        return out

    buffered = shapely_transform(metric_circle, _to_wgs)
    assert isinstance(buffered, Polygon)
    return buffered


def build_coverage_map(
    demand_df: pd.DataFrame,
    candidate_df: pd.DataFrame,
    radius_m: float,
    demand_id_col: str = "station_id",
    candidate_id_col: str = "candidate_id",
) -> dict[str, list[str]]:
    """Map each demand node ID to candidate IDs within radius_m (sorted by distance)."""
    if radius_m <= 0.0:
        raise ValueError("radius_m must be positive.")

    demand_ids = demand_df[demand_id_col].astype(str).tolist()
    candidate_ids = candidate_df[candidate_id_col].astype(str).tolist()
    if not demand_ids or not candidate_ids:
        return {did: [] for did in demand_ids}

    dist_matrix = haversine_distance_matrix(
        demand_df[["latitude", "longitude"]].to_numpy(dtype=float),
        candidate_df[["latitude", "longitude"]].to_numpy(dtype=float),
    )

    coverage: dict[str, list[str]] = {}
    for row_idx, did in enumerate(demand_ids):
        within_idx = np.where(dist_matrix[row_idx] <= radius_m)[0]
        ordered = within_idx[np.argsort(dist_matrix[row_idx, within_idx])]
        coverage[did] = [candidate_ids[int(c_idx)] for c_idx in ordered]
    return coverage


def build_conflict_pairs(
    candidate_df: pd.DataFrame,
    min_spacing_m: float,
    candidate_id_col: str = "candidate_id",
) -> list[tuple[str, str]]:
    """Identify unique candidate pairs (j < k) closer than min_spacing_m meters."""
    if min_spacing_m < 0.0:
        raise ValueError("min_spacing_m must be non-negative.")

    candidate_ids = candidate_df[candidate_id_col].astype(str).tolist()
    if len(candidate_ids) < 2 or min_spacing_m == 0.0:
        return []

    coords = candidate_df[["latitude", "longitude"]].to_numpy(dtype=float)
    dist_matrix = haversine_distance_matrix(coords, coords)
    upper_i, upper_j = np.where(np.triu(dist_matrix < min_spacing_m, k=1))

    return [
        (candidate_ids[int(i)], candidate_ids[int(j)])
        for i, j in zip(upper_i, upper_j)
    ]
