"""Deterministic synthetic data generator calibrated to Sea of Marmara literature.

Generates four linked files under data/synthetic/:
- stations.csv: 32 coastal monitoring stations across 9 Marmara pilot regions.
- habitats.geojson: 32 organic Shapely polygon features linked 1-to-1 to stations.
- mooring_candidates.csv: Candidate eco-mooring buoy sites with conflict pairs.
- interventions.csv: Regional conservation/restoration packages in TL.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from shapely.geometry import Polygon

from src.config import (
    BLUE_CARBON_RATES_TCO2_PER_HA_YR,
    DEFAULT_SEED,
    SCIENTIFIC_CONSTANTS,
    SYNTHETIC_DATA_DIR,
)

METERS_PER_DEG_LAT: float = 111_132.0


@dataclass(frozen=True)
class StationSeedSpec:
    """Base calibration specification for a synthetic Marmara station."""

    station_id: str
    station_name: str
    region: str
    latitude: float
    longitude: float
    dominant_seagrass: str
    base_depth_m: float
    base_area_m2: float
    base_continuity: float
    base_pinna: int
    base_juvenile_ratio: float
    base_pressure: float


STATION_SPECS: tuple[StationSeedSpec, ...] = (
    # Erdek Bay (6 stations; flagship monitored population, ~0.57 juvenile ratio)
    StationSeedSpec("ST-01", "Erdek - Ocaklar Cove", "erdek_bay", 40.4430, 27.7720, "posidonia_oceanica", 4.2, 14500.0, 82.0, 148, 0.58, 76.0),
    StationSeedSpec("ST-02", "Erdek - Narli Shallows", "erdek_bay", 40.4780, 27.6880, "mixed_seagrass", 5.0, 11200.0, 78.0, 118, 0.59, 62.0),
    StationSeedSpec("ST-03", "Erdek - West Bay", "erdek_bay", 40.3980, 27.7820, "cymodocea_nodosa", 3.4, 8400.0, 68.0, 92, 0.56, 82.0),
    StationSeedSpec("ST-04", "Erdek - Tavsan Island", "erdek_bay", 40.3760, 27.7740, "posidonia_oceanica", 5.8, 12800.0, 85.0, 134, 0.57, 55.0),
    StationSeedSpec("ST-05", "Erdek - Duzler Coast", "erdek_bay", 40.3780, 27.8480, "mixed_seagrass", 3.8, 7600.0, 64.0, 84, 0.55, 71.0),
    StationSeedSpec("ST-06", "Erdek - Kyzikos Outer Sand", "erdek_bay", 40.3880, 27.8320, "bare_sand", 7.2, 0.0, 18.0, 85, 0.54, 68.0),
    # Kapidag Peninsula (4 stations; high ecological value, lower anchoring pressure)
    StationSeedSpec("ST-07", "Kapidag - Ilhanlar Bay", "kapidag_peninsula", 40.4950, 27.7560, "posidonia_oceanica", 5.5, 16500.0, 91.0, 152, 0.48, 26.0),
    StationSeedSpec("ST-08", "Kapidag - Turankoy Cove", "kapidag_peninsula", 40.5200, 27.8450, "posidonia_oceanica", 4.8, 14000.0, 88.0, 128, 0.45, 34.0),
    StationSeedSpec("ST-09", "Kapidag - Ormanli Reef", "kapidag_peninsula", 40.5260, 27.9120, "mixed_seagrass", 6.2, 13200.0, 86.0, 114, 0.44, 24.0),
    StationSeedSpec("ST-10", "Kapidag - Ballipinar East", "kapidag_peninsula", 40.5030, 27.9860, "cymodocea_nodosa", 4.1, 9800.0, 79.0, 88, 0.46, 30.0),
    # Marmara Island (4 stations; dense sanctuary meadows)
    StationSeedSpec("ST-11", "Marmara Island - Cinarli", "marmara_island", 40.6060, 27.5510, "posidonia_oceanica", 6.0, 18200.0, 93.0, 168, 0.49, 28.0),
    StationSeedSpec("ST-12", "Marmara Island - Saraylar North", "marmara_island", 40.6680, 27.6680, "posidonia_oceanica", 6.8, 15600.0, 87.0, 136, 0.43, 38.0),
    StationSeedSpec("ST-13", "Marmara Island - Asmali Cove", "marmara_island", 40.6180, 27.7240, "mixed_seagrass", 5.2, 12400.0, 84.0, 110, 0.45, 32.0),
    StationSeedSpec("ST-14", "Marmara Island - Topagac Bay", "marmara_island", 40.5880, 27.6660, "posidonia_oceanica", 4.6, 13800.0, 81.0, 122, 0.47, 45.0),
    # Avsa Island (3 stations; heavy summer boat anchoring pressure)
    StationSeedSpec("ST-15", "Avsa - Yigitler Bay", "avsa_island", 40.5110, 27.5170, "posidonia_oceanica", 4.4, 10500.0, 72.0, 96, 0.51, 88.0),
    StationSeedSpec("ST-16", "Avsa - Altinkum Cove", "avsa_island", 40.4950, 27.5030, "mixed_seagrass", 3.9, 8900.0, 65.0, 82, 0.53, 91.0),
    StationSeedSpec("ST-17", "Avsa - Cinar Anchor Zone", "avsa_island", 40.4970, 27.4790, "bare_sand", 6.5, 0.0, 16.0, 70, 0.42, 86.0),
    # Pasalimani Island (3 stations)
    StationSeedSpec("ST-18", "Pasalimani - Poyrazli Cove", "pasalimani_island", 40.4960, 27.6380, "posidonia_oceanica", 5.1, 12100.0, 84.0, 104, 0.46, 36.0),
    StationSeedSpec("ST-19", "Pasalimani - Harmanli Bay", "pasalimani_island", 40.4780, 27.6120, "mixed_seagrass", 4.3, 9400.0, 77.0, 86, 0.48, 44.0),
    StationSeedSpec("ST-20", "Pasalimani - Tuzla Bay", "pasalimani_island", 40.5020, 27.6040, "cymodocea_nodosa", 3.6, 7800.0, 74.0, 74, 0.50, 48.0),
    # Tuzla Coast (3 stations; surviving 50-100 m2 Cymodocea nodosa micro-pockets)
    StationSeedSpec("ST-21", "Tuzla - Mercan Pocket", "tuzla_coast", 40.8120, 29.2950, "cymodocea_nodosa", 2.8, 85.0, 42.0, 28, 0.39, 89.0),
    StationSeedSpec("ST-22", "Tuzla - Kamil Abduc Pocket", "tuzla_coast", 40.8180, 29.2790, "cymodocea_nodosa", 2.4, 64.0, 38.0, 22, 0.36, 84.0),
    StationSeedSpec("ST-23", "Tuzla - Cape Shelter Pocket", "tuzla_coast", 40.8060, 29.3140, "cymodocea_nodosa", 3.1, 94.0, 46.0, 31, 0.41, 81.0),
    # Princes' Islands (3 stations; intense recreational yacht anchoring)
    StationSeedSpec("ST-24", "Princes' Islands - Burgazada Kalpazankaya", "princes_islands", 40.8790, 29.0550, "mixed_seagrass", 5.3, 7200.0, 58.0, 68, 0.40, 87.0),
    StationSeedSpec("ST-25", "Princes' Islands - Heybeliada Cam Limani", "princes_islands", 40.8690, 29.0880, "posidonia_oceanica", 5.8, 8600.0, 62.0, 78, 0.42, 92.0),
    StationSeedSpec("ST-26", "Princes' Islands - Buyukada Yorukali Sand", "princes_islands", 40.8580, 29.1090, "bare_sand", 7.4, 0.0, 14.0, 65, 0.35, 90.0),
    # Armutlu / Gemlik (3 stations; moderate-high coastal pressure, restoration need)
    StationSeedSpec("ST-27", "Armutlu - Bozburun Shallows", "armutlu_gemlik", 40.5250, 28.7820, "cymodocea_nodosa", 4.5, 6400.0, 54.0, 58, 0.44, 66.0),
    StationSeedSpec("ST-28", "Armutlu - Fistikli Cove", "armutlu_gemlik", 40.4830, 28.8680, "mixed_seagrass", 5.0, 7100.0, 59.0, 64, 0.45, 63.0),
    StationSeedSpec("ST-29", "Gemlik - Narli Outer Sand", "armutlu_gemlik", 40.4680, 28.9940, "bare_sand", 7.8, 0.0, 12.0, 52, 0.38, 74.0),
    # Canakkale Transition Zone (3 stations; salinity-barrier corridor)
    StationSeedSpec("ST-30", "Canakkale Transition - Gelibolu North", "canakkale_transition", 40.4320, 26.7200, "posidonia_oceanica", 6.4, 15800.0, 89.0, 142, 0.52, 31.0),
    StationSeedSpec("ST-31", "Canakkale Transition - Sarkoy Coast", "canakkale_transition", 40.6080, 27.1150, "mixed_seagrass", 5.6, 11600.0, 78.0, 98, 0.49, 49.0),
    StationSeedSpec("ST-32", "Canakkale Transition - Karabiga Shallows", "canakkale_transition", 40.4050, 27.3150, "posidonia_oceanica", 5.2, 13400.0, 83.0, 116, 0.50, 41.0),
)

HIGH_PRESSURE_EXPANDED_REGIONS: tuple[str, ...] = (
    "erdek_bay",
    "avsa_island",
    "tuzla_coast",
    "princes_islands",
    "armutlu_gemlik",
)


@dataclass(frozen=True)
class GeneratedDataset:
    """In-memory bundle of all generated synthetic datasets."""

    stations: pd.DataFrame
    habitats: dict[str, Any]
    mooring_candidates: pd.DataFrame
    interventions: pd.DataFrame


def _offset_lat_lon(
    lat: float,
    lon: float,
    distance_m: float,
    bearing_rad: float,
) -> tuple[float, float]:
    """Offset WGS84 coordinates by a local metric distance and bearing."""
    meters_per_deg_lon = 111_320.0 * math.cos(math.radians(lat))
    d_north = distance_m * math.cos(bearing_rad)
    d_east = distance_m * math.sin(bearing_rad)
    return (
        round(lat + d_north / METERS_PER_DEG_LAT, 6),
        round(lon + d_east / meters_per_deg_lon, 6),
    )


def _anchoring_risk_level(pressure_idx: float) -> str:
    """Map numeric anchoring pressure (0-100) to categorical risk level."""
    if pressure_idx < 35.0:
        return "low"
    if pressure_idx < 60.0:
        return "medium"
    if pressure_idx < 80.0:
        return "high"
    return "critical"


def _build_stations(rng: np.random.Generator) -> pd.DataFrame:
    """Generate the 32 coastal monitoring stations calibrated to literature."""
    rows: list[dict[str, Any]] = []
    for spec in STATION_SPECS:
        is_bare = spec.dominant_seagrass == "bare_sand"
        is_tuzla = spec.region == "tuzla_coast"

        if is_bare:
            depth_m = float(np.clip(spec.base_depth_m + rng.uniform(-0.4, 0.4), 5.5, 9.0))
            area_m2 = 0.0
        elif is_tuzla:
            depth_m = float(np.clip(spec.base_depth_m + rng.uniform(-0.2, 0.2), 1.5, 4.0))
            area_m2 = float(
                np.clip(
                    spec.base_area_m2 + rng.uniform(-4.0, 4.0),
                    SCIENTIFIC_CONSTANTS.tuzla_pocket_min_m2,
                    SCIENTIFIC_CONSTANTS.tuzla_pocket_max_m2,
                )
            )
        else:
            depth_m = float(
                np.clip(
                    spec.base_depth_m + rng.uniform(-0.35, 0.35),
                    1.5,
                    SCIENTIFIC_CONSTANTS.seagrass_max_depth_m,
                )
            )
            area_m2 = float(max(500.0, spec.base_area_m2 * rng.uniform(0.94, 1.06)))

        continuity = float(np.clip(spec.base_continuity + rng.uniform(-2.5, 2.5), 5.0, 98.0))
        pressure = float(np.clip(spec.base_pressure + rng.uniform(-2.5, 2.5), 5.0, 98.0))
        pinna_count = int(max(10, round(spec.base_pinna * rng.uniform(0.95, 1.05))))
        juvenile_ratio = float(np.clip(spec.base_juvenile_ratio + rng.uniform(-0.02, 0.02), 0.20, 0.75))

        if is_bare:
            blue_carbon = round(BLUE_CARBON_RATES_TCO2_PER_HA_YR["bare_sand"] * 0.15, 3)
        else:
            rate = BLUE_CARBON_RATES_TCO2_PER_HA_YR[spec.dominant_seagrass]
            blue_carbon = round((area_m2 / 10_000.0) * rate * (0.6 + 0.4 * continuity / 100.0), 3)

        mortality_risk = round(float(np.clip(0.05 + 0.27 * (pressure / 100.0), 0.05, 0.32)), 3)

        rows.append(
            {
                "station_id": spec.station_id,
                "station_name": spec.station_name,
                "region": spec.region,
                "latitude": round(spec.latitude, 6),
                "longitude": round(spec.longitude, 6),
                "depth_m": round(depth_m, 2),
                "dominant_seagrass": spec.dominant_seagrass,
                "seagrass_area_m2": round(area_m2, 1),
                "habitat_continuity_idx": round(continuity, 1),
                "pinna_count": pinna_count,
                "juvenile_ratio": round(juvenile_ratio, 3),
                "blue_carbon_tco2_yr": blue_carbon,
                "anchoring_pressure_idx": round(pressure, 1),
                "anthropogenic_mortality_risk": mortality_risk,
            }
        )

    df = pd.DataFrame(rows)

    # Calibrate bare_sand pinna counts so seagrass habitats hold ~84.4% of total Pinna nobilis.
    seagrass_mask = df["dominant_seagrass"] != "bare_sand"
    bare_mask = ~seagrass_mask
    seagrass_pinna_total = int(df.loc[seagrass_mask, "pinna_count"].sum())
    target_share = SCIENTIFIC_CONSTANTS.target_seagrass_pinna_share
    target_bare_total = max(
        int(bare_mask.sum()),
        round(seagrass_pinna_total * (1.0 - target_share) / target_share),
    )

    bare_weights = df.loc[bare_mask, "pinna_count"].to_numpy(dtype=float)
    bare_weights = bare_weights / bare_weights.sum()
    bare_allocated = np.floor(bare_weights * target_bare_total).astype(int)
    remainder = target_bare_total - int(bare_allocated.sum())
    if remainder > 0:
        order = np.argsort(-(bare_weights * target_bare_total - bare_allocated))
        for idx in order[:remainder]:
            bare_allocated[idx] += 1
    df.loc[bare_mask, "pinna_count"] = bare_allocated

    # Calibrate Erdek Bay population-weighted juvenile ratio to ~0.57.
    erdek_mask = df["region"] == "erdek_bay"
    erdek_weights = df.loc[erdek_mask, "pinna_count"].to_numpy(dtype=float)
    erdek_ratios = df.loc[erdek_mask, "juvenile_ratio"].to_numpy(dtype=float)
    current_weighted = float(np.average(erdek_ratios, weights=erdek_weights))
    shift = SCIENTIFIC_CONSTANTS.erdek_target_juvenile_ratio - current_weighted
    df.loc[erdek_mask, "juvenile_ratio"] = np.round(
        np.clip(erdek_ratios + shift, 0.35, 0.70), 3
    )

    return df


def _build_organic_polygon(
    lat: float,
    lon: float,
    target_area_m2: float,
    rng: np.random.Generator,
) -> Polygon:
    """Create a valid 10-vertex organic Shapely Polygon matching target_area_m2."""
    n_vertices = 10
    angles = np.linspace(0.0, 2.0 * math.pi, n_vertices, endpoint=False)
    radii_factors = rng.uniform(0.80, 1.22, size=n_vertices)
    local_pts = [
        (float(r * math.cos(a)), float(r * math.sin(a)))
        for a, r in zip(angles, radii_factors)
    ]
    unit_poly = Polygon(local_pts)
    scale = math.sqrt(target_area_m2 / unit_poly.area)

    meters_per_deg_lon = 111_320.0 * math.cos(math.radians(lat))
    wgs_coords = [
        (
            round(lon + (x * scale) / meters_per_deg_lon, 7),
            round(lat + (y * scale) / METERS_PER_DEG_LAT, 7),
        )
        for x, y in local_pts
    ]
    wgs_coords.append(wgs_coords[0])
    poly = Polygon(wgs_coords)
    if not poly.is_valid:
        poly = poly.buffer(0)
    return poly


def _build_habitats_geojson(
    stations_df: pd.DataFrame,
    rng: np.random.Generator,
) -> dict[str, Any]:
    """Generate a GeoJSON FeatureCollection of habitat polygons linked to stations."""
    features: list[dict[str, Any]] = []
    for idx, row in stations_df.iterrows():
        area_m2 = float(row["seagrass_area_m2"])
        footprint_m2 = area_m2 if area_m2 > 0.0 else 1200.0
        poly = _build_organic_polygon(
            lat=float(row["latitude"]),
            lon=float(row["longitude"]),
            target_area_m2=footprint_m2,
            rng=rng,
        )
        density = round(float(row["pinna_count"]) / (footprint_m2 / 100.0), 2)
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[float(x), float(y)] for x, y in poly.exterior.coords]],
                },
                "properties": {
                    "habitat_id": f"HAB-{idx + 1:02d}",
                    "station_id": str(row["station_id"]),
                    "region": str(row["region"]),
                    "species": str(row["dominant_seagrass"]),
                    "area_m2": round(area_m2, 1),
                    "continuity_idx": float(row["habitat_continuity_idx"]),
                    "pinna_density_per_100m2": density,
                    "anchoring_risk_level": _anchoring_risk_level(
                        float(row["anchoring_pressure_idx"])
                    ),
                },
            }
        )

    return {"type": "FeatureCollection", "features": features}


def _build_mooring_candidates(
    stations_df: pd.DataFrame,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Generate candidate eco-mooring points with realistic spacing conflicts."""
    rows: list[dict[str, Any]] = []
    counter = 1

    for _, row in stations_df.iterrows():
        lat0 = float(row["latitude"])
        lon0 = float(row["longitude"])
        base_depth = float(row["depth_m"])
        pressure = float(row["anchoring_pressure_idx"])

        # Candidate 1: prime placement within 75-135 m of station
        bearing_1 = float(rng.uniform(0.0, 2.0 * math.pi))
        dist_1 = float(rng.uniform(75.0, 135.0))
        lat_1, lon_1 = _offset_lat_lon(lat0, lon0, dist_1, bearing_1)

        # Candidate 2: 52-68 m from Candidate 1 (triggers default d_min=80 m conflict)
        bearing_12 = bearing_1 + float(rng.uniform(-0.45, 0.45))
        dist_12 = float(rng.uniform(52.0, 68.0))
        lat_2, lon_2 = _offset_lat_lon(lat_1, lon_1, dist_12, bearing_12)

        candidate_coords = [(lat_1, lon_1), (lat_2, lon_2)]

        # Candidate 3 for high-pressure stations: opposite quadrant, non-conflicting
        if pressure >= 70.0:
            bearing_3 = bearing_1 + math.pi + float(rng.uniform(-0.35, 0.35))
            dist_3 = float(rng.uniform(140.0, 225.0))
            lat_3, lon_3 = _offset_lat_lon(lat0, lon0, dist_3, bearing_3)
            candidate_coords.append((lat_3, lon_3))

        for lat_c, lon_c in candidate_coords:
            depth_c = round(float(np.clip(base_depth + rng.uniform(0.8, 3.2), 3.0, 12.0)), 1)
            install_cost = float(
                round(220_000.0 * (0.85 + 0.03 * depth_c + rng.uniform(-0.04, 0.06)), -3)
            )
            boat_cap = int(rng.choice([1, 2, 2, 3]))
            rows.append(
                {
                    "candidate_id": f"MC-{counter:03d}",
                    "nearest_station_id": str(row["station_id"]),
                    "region": str(row["region"]),
                    "latitude": lat_c,
                    "longitude": lon_c,
                    "depth_m": depth_c,
                    "install_cost_tl": install_cost,
                    "boat_capacity": boat_cap,
                }
            )
            counter += 1

    return pd.DataFrame(rows)


def _build_interventions(
    stations_df: pd.DataFrame,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Generate regional conservation and restoration portfolio packages in TL."""
    rows: list[dict[str, Any]] = []
    pkg_idx = 1

    for region, group in stations_df.groupby("region", sort=False):
        flagship = group.sort_values("pinna_count", ascending=False).iloc[0]
        flagship_station_id = str(flagship["station_id"])

        reg_pinna = float(group["pinna_count"].sum())
        reg_carbon = float(group["blue_carbon_tco2_yr"].sum())
        reg_pressure = float(group["anchoring_pressure_idx"].mean()) / 100.0
        n_stations = len(group)

        # 1. Monitoring package (prerequisite for seagrass restoration)
        mon_id = f"PKG-{pkg_idx:03d}"
        pkg_idx += 1
        mon_cost = float(round((350_000.0 + 25_000.0 * n_stations) * rng.uniform(0.95, 1.05), -3))
        mon_pinna = max(8, int(round(reg_pinna * rng.uniform(0.11, 0.15))))
        mon_carbon = round(max(0.25, reg_carbon * rng.uniform(0.08, 0.12)), 2)
        rows.append(
            {
                "package_id": mon_id,
                "region": str(region),
                "station_id": flagship_station_id,
                "intervention_type": "monitoring",
                "scale_tier": "standard",
                "cost_tl": mon_cost,
                "protected_pinna": mon_pinna,
                "blue_carbon_tco2_yr": mon_carbon,
                "duration_months": 12,
                "requires_package_id": "",
            }
        )

        # 2. Eco-mooring standard package (Pinna-protection dominant)
        moor_id = f"PKG-{pkg_idx:03d}"
        pkg_idx += 1
        moor_cost = float(round((800_000.0 + 45_000.0 * n_stations) * rng.uniform(0.95, 1.05), -3))
        moor_pinna = max(
            18,
            int(round(reg_pinna * (0.30 + 0.22 * reg_pressure) * rng.uniform(0.94, 1.06))),
        )
        moor_carbon = round(max(0.45, reg_carbon * rng.uniform(0.22, 0.30)), 2)
        rows.append(
            {
                "package_id": moor_id,
                "region": str(region),
                "station_id": flagship_station_id,
                "intervention_type": "eco_mooring",
                "scale_tier": "standard",
                "cost_tl": moor_cost,
                "protected_pinna": moor_pinna,
                "blue_carbon_tco2_yr": moor_carbon,
                "duration_months": 12,
                "requires_package_id": "",
            }
        )

        # 3. Seagrass restoration standard package (Blue-carbon dominant; requires monitoring)
        rest_id = f"PKG-{pkg_idx:03d}"
        pkg_idx += 1
        rest_cost = float(round((760_000.0 + 60_000.0 * n_stations) * rng.uniform(0.94, 1.06), -3))
        rest_pinna = max(10, int(round(reg_pinna * rng.uniform(0.14, 0.20))))
        rest_carbon = round(
            reg_carbon * rng.uniform(0.38, 0.52) + rng.uniform(1.1, 2.6),
            2,
        )
        rows.append(
            {
                "package_id": rest_id,
                "region": str(region),
                "station_id": flagship_station_id,
                "intervention_type": "seagrass_restoration",
                "scale_tier": "standard",
                "cost_tl": rest_cost,
                "protected_pinna": rest_pinna,
                "blue_carbon_tco2_yr": rest_carbon,
                "duration_months": 24,
                "requires_package_id": mon_id,
            }
        )

        # 4. Awareness & coastal outreach package (high cost-efficiency)
        aware_id = f"PKG-{pkg_idx:03d}"
        pkg_idx += 1
        aware_cost = float(round(210_000.0 * rng.uniform(0.90, 1.15), -3))
        aware_pinna = max(6, int(round(reg_pinna * rng.uniform(0.08, 0.12))))
        aware_carbon = round(max(0.20, reg_carbon * rng.uniform(0.06, 0.10)), 2)
        rows.append(
            {
                "package_id": aware_id,
                "region": str(region),
                "station_id": flagship_station_id,
                "intervention_type": "awareness",
                "scale_tier": "standard",
                "cost_tl": aware_cost,
                "protected_pinna": aware_pinna,
                "blue_carbon_tco2_yr": aware_carbon,
                "duration_months": 6,
                "requires_package_id": "",
            }
        )

        # 5. Expanded eco-mooring tier for high-pressure regions
        if str(region) in HIGH_PRESSURE_EXPANDED_REGIONS:
            exp_id = f"PKG-{pkg_idx:03d}"
            pkg_idx += 1
            rows.append(
                {
                    "package_id": exp_id,
                    "region": str(region),
                    "station_id": flagship_station_id,
                    "intervention_type": "eco_mooring",
                    "scale_tier": "expanded",
                    "cost_tl": float(round(moor_cost * 1.75, -3)),
                    "protected_pinna": max(moor_pinna + 10, int(round(moor_pinna * 1.55))),
                    "blue_carbon_tco2_yr": round(moor_carbon * 1.50, 2),
                    "duration_months": 18,
                    "requires_package_id": "",
                }
            )

    return pd.DataFrame(rows)


def generate_all_datasets(
    output_dir: Path | None = SYNTHETIC_DATA_DIR,
    seed: int = DEFAULT_SEED,
) -> GeneratedDataset:
    """Generate deterministic Sea of Marmara datasets and optionally persist to disk."""
    rng = np.random.default_rng(seed)

    stations = _build_stations(rng)
    habitats = _build_habitats_geojson(stations, rng)
    mooring_candidates = _build_mooring_candidates(stations, rng)
    interventions = _build_interventions(stations, rng)

    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        stations.to_csv(output_dir / "stations.csv", index=False)
        with (output_dir / "habitats.geojson").open("w", encoding="utf-8") as fh:
            json.dump(habitats, fh, indent=2)
        mooring_candidates.to_csv(output_dir / "mooring_candidates.csv", index=False)
        interventions.to_csv(output_dir / "interventions.csv", index=False)

    return GeneratedDataset(
        stations=stations,
        habitats=habitats,
        mooring_candidates=mooring_candidates,
        interventions=interventions,
    )


if __name__ == "__main__":
    dataset = generate_all_datasets(output_dir=SYNTHETIC_DATA_DIR, seed=DEFAULT_SEED)
    print(
        f"Generated synthetic datasets in {SYNTHETIC_DATA_DIR}: "
        f"stations={len(dataset.stations)}, "
        f"habitats={len(dataset.habitats['features'])}, "
        f"mooring_candidates={len(dataset.mooring_candidates)}, "
        f"interventions={len(dataset.interventions)}"
    )
