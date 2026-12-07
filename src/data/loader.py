"""Data loading and strict schema/domain validation for Marmara Blue-DSS."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from shapely.geometry import shape

from src.config import (
    DEFAULT_SEED,
    SCIENTIFIC_CONSTANTS,
    SYNTHETIC_DATA_DIR,
    VALID_INTERVENTION_TYPES,
    VALID_REGIONS,
    VALID_RISK_LEVELS,
    VALID_SCALE_TIERS,
    VALID_SEAGRASS_TYPES,
)
from src.data.generator import generate_all_datasets

STATIONS_REQUIRED_COLUMNS: tuple[str, ...] = (
    "station_id",
    "station_name",
    "region",
    "latitude",
    "longitude",
    "depth_m",
    "dominant_seagrass",
    "seagrass_area_m2",
    "habitat_continuity_idx",
    "pinna_count",
    "juvenile_ratio",
    "blue_carbon_tco2_yr",
    "anchoring_pressure_idx",
    "anthropogenic_mortality_risk",
)

MOORING_REQUIRED_COLUMNS: tuple[str, ...] = (
    "candidate_id",
    "nearest_station_id",
    "region",
    "latitude",
    "longitude",
    "depth_m",
    "install_cost_tl",
    "boat_capacity",
)

INTERVENTIONS_REQUIRED_COLUMNS: tuple[str, ...] = (
    "package_id",
    "region",
    "station_id",
    "intervention_type",
    "scale_tier",
    "cost_tl",
    "protected_pinna",
    "blue_carbon_tco2_yr",
    "duration_months",
    "requires_package_id",
)

HABITAT_REQUIRED_PROPERTIES: tuple[str, ...] = (
    "habitat_id",
    "station_id",
    "region",
    "species",
    "area_m2",
    "continuity_idx",
    "pinna_density_per_100m2",
    "anchoring_risk_level",
)


@dataclass(frozen=True)
class LoadedDataset:
    """Validated bundle of all four project datasets."""

    stations: pd.DataFrame
    habitats: dict[str, Any]
    mooring_candidates: pd.DataFrame
    interventions: pd.DataFrame


def _check_required_columns(df: pd.DataFrame, required: tuple[str, ...], name: str) -> None:
    """Verify required columns exist and dataframe is non-empty."""
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"{name} is missing required columns: {missing}")
    if df.empty:
        raise ValueError(f"{name} must not be empty.")


def _check_marmara_coordinates(df: pd.DataFrame, name: str) -> None:
    """Verify latitude and longitude values lie within Sea of Marmara bounds."""
    lat_min, lat_max = SCIENTIFIC_CONSTANTS.marmara_lat_bounds
    lon_min, lon_max = SCIENTIFIC_CONSTANTS.marmara_lon_bounds
    if not df["latitude"].between(lat_min, lat_max).all():
        raise ValueError(f"{name} contains latitude outside Marmara bounds {lat_min}..{lat_max}.")
    if not df["longitude"].between(lon_min, lon_max).all():
        raise ValueError(f"{name} contains longitude outside Marmara bounds {lon_min}..{lon_max}.")


def validate_stations(df: pd.DataFrame) -> pd.DataFrame:
    """Validate stations schema, uniqueness, and domain bounds."""
    _check_required_columns(df, STATIONS_REQUIRED_COLUMNS, "stations")
    clean = df.copy()

    if clean[list(STATIONS_REQUIRED_COLUMNS)].isna().any().any():
        raise ValueError("stations contains missing (NaN) values in required columns.")
    if not clean["station_id"].is_unique:
        raise ValueError("stations.station_id must be unique.")

    invalid_regions = set(clean["region"].unique()) - set(VALID_REGIONS)
    if invalid_regions:
        raise ValueError(f"stations contains invalid regions: {sorted(invalid_regions)}")

    invalid_species = set(clean["dominant_seagrass"].unique()) - set(VALID_SEAGRASS_TYPES)
    if invalid_species:
        raise ValueError(f"stations contains invalid dominant_seagrass: {sorted(invalid_species)}")

    numeric_cols = (
        "latitude",
        "longitude",
        "depth_m",
        "seagrass_area_m2",
        "habitat_continuity_idx",
        "pinna_count",
        "juvenile_ratio",
        "blue_carbon_tco2_yr",
        "anchoring_pressure_idx",
        "anthropogenic_mortality_risk",
    )
    for col in numeric_cols:
        if not pd.api.types.is_numeric_dtype(clean[col]):
            raise ValueError(f"stations.{col} must be numeric.")

    _check_marmara_coordinates(clean, "stations")

    if (clean["depth_m"] <= 0).any() or (clean["depth_m"] > 20.0).any():
        raise ValueError("stations.depth_m must be in (0, 20].")
    if (clean["seagrass_area_m2"] < 0).any():
        raise ValueError("stations.seagrass_area_m2 must be non-negative.")
    if not clean["habitat_continuity_idx"].between(0.0, 100.0).all():
        raise ValueError("stations.habitat_continuity_idx must be in [0, 100].")
    if (clean["pinna_count"] < 0).any():
        raise ValueError("stations.pinna_count must be non-negative.")
    if not clean["juvenile_ratio"].between(0.0, 1.0).all():
        raise ValueError("stations.juvenile_ratio must be in [0, 1].")
    if (clean["blue_carbon_tco2_yr"] < 0).any():
        raise ValueError("stations.blue_carbon_tco2_yr must be non-negative.")
    if not clean["anchoring_pressure_idx"].between(0.0, 100.0).all():
        raise ValueError("stations.anchoring_pressure_idx must be in [0, 100].")
    if not clean["anthropogenic_mortality_risk"].between(0.0, 1.0).all():
        raise ValueError("stations.anthropogenic_mortality_risk must be in [0, 1].")

    return clean


def validate_habitats(
    geojson: dict[str, Any],
    valid_station_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Validate habitats GeoJSON FeatureCollection, properties, and polygon geometry."""
    if geojson.get("type") != "FeatureCollection":
        raise ValueError("habitats.geojson must have type='FeatureCollection'.")
    features = geojson.get("features")
    if not isinstance(features, list) or not features:
        raise ValueError("habitats.geojson must contain a non-empty 'features' list.")

    seen_habitat_ids: set[str] = set()
    for feat in features:
        props = feat.get("properties") or {}
        missing_props = [p for p in HABITAT_REQUIRED_PROPERTIES if p not in props]
        if missing_props:
            raise ValueError(f"Habitat feature missing properties: {missing_props}")

        hab_id = str(props["habitat_id"])
        if hab_id in seen_habitat_ids:
            raise ValueError(f"Duplicate habitat_id found: {hab_id}")
        seen_habitat_ids.add(hab_id)

        if props["region"] not in VALID_REGIONS:
            raise ValueError(f"Habitat {hab_id} has invalid region: {props['region']}")
        if props["species"] not in VALID_SEAGRASS_TYPES:
            raise ValueError(f"Habitat {hab_id} has invalid species: {props['species']}")
        if props["anchoring_risk_level"] not in VALID_RISK_LEVELS:
            raise ValueError(
                f"Habitat {hab_id} has invalid anchoring_risk_level: {props['anchoring_risk_level']}"
            )

        station_id = str(props["station_id"])
        if valid_station_ids is not None and station_id not in valid_station_ids:
            raise ValueError(f"Habitat {hab_id} references unknown station_id: {station_id}")

        geom_dict = feat.get("geometry")
        if not geom_dict or geom_dict.get("type") not in ("Polygon", "MultiPolygon"):
            raise ValueError(f"Habitat {hab_id} must have Polygon or MultiPolygon geometry.")
        geom = shape(geom_dict)
        if not geom.is_valid or geom.area <= 0.0:
            raise ValueError(f"Habitat {hab_id} has an invalid or zero-area Shapely geometry.")

    return geojson


def validate_mooring_candidates(
    df: pd.DataFrame,
    valid_station_ids: set[str] | None = None,
) -> pd.DataFrame:
    """Validate candidate eco-mooring table and foreign-key references."""
    _check_required_columns(df, MOORING_REQUIRED_COLUMNS, "mooring_candidates")
    clean = df.copy()

    if clean[list(MOORING_REQUIRED_COLUMNS)].isna().any().any():
        raise ValueError("mooring_candidates contains missing (NaN) values.")
    if not clean["candidate_id"].is_unique:
        raise ValueError("mooring_candidates.candidate_id must be unique.")

    invalid_regions = set(clean["region"].unique()) - set(VALID_REGIONS)
    if invalid_regions:
        raise ValueError(f"mooring_candidates contains invalid regions: {sorted(invalid_regions)}")

    if valid_station_ids is not None:
        unknown = set(clean["nearest_station_id"].astype(str).unique()) - valid_station_ids
        if unknown:
            raise ValueError(f"mooring_candidates references unknown station_ids: {sorted(unknown)}")

    _check_marmara_coordinates(clean, "mooring_candidates")

    if (clean["depth_m"] <= 0).any():
        raise ValueError("mooring_candidates.depth_m must be positive.")
    if (clean["install_cost_tl"] <= 0).any():
        raise ValueError("mooring_candidates.install_cost_tl must be positive.")
    if (clean["boat_capacity"] <= 0).any():
        raise ValueError("mooring_candidates.boat_capacity must be positive.")

    return clean


def validate_interventions(
    df: pd.DataFrame,
    valid_station_ids: set[str] | None = None,
) -> pd.DataFrame:
    """Validate regional intervention packages and prerequisite links."""
    _check_required_columns(df, INTERVENTIONS_REQUIRED_COLUMNS, "interventions")
    clean = df.copy()

    # Normalize optional prerequisite column cleanly (empty string when no prerequisite).
    clean.loc[:, "requires_package_id"] = (
        clean["requires_package_id"].fillna("").astype(str).str.strip()
    )

    non_prereq_cols = [c for c in INTERVENTIONS_REQUIRED_COLUMNS if c != "requires_package_id"]
    if clean[non_prereq_cols].isna().any().any():
        raise ValueError("interventions contains missing (NaN) values in required columns.")
    if not clean["package_id"].is_unique:
        raise ValueError("interventions.package_id must be unique.")

    invalid_regions = set(clean["region"].unique()) - set(VALID_REGIONS)
    if invalid_regions:
        raise ValueError(f"interventions contains invalid regions: {sorted(invalid_regions)}")

    invalid_types = set(clean["intervention_type"].unique()) - set(VALID_INTERVENTION_TYPES)
    if invalid_types:
        raise ValueError(f"interventions contains invalid intervention_type: {sorted(invalid_types)}")

    invalid_tiers = set(clean["scale_tier"].unique()) - set(VALID_SCALE_TIERS)
    if invalid_tiers:
        raise ValueError(f"interventions contains invalid scale_tier: {sorted(invalid_tiers)}")

    if valid_station_ids is not None:
        unknown = set(clean["station_id"].astype(str).unique()) - valid_station_ids
        if unknown:
            raise ValueError(f"interventions references unknown station_ids: {sorted(unknown)}")

    if (clean["cost_tl"] <= 0).any():
        raise ValueError("interventions.cost_tl must be positive.")
    if (clean["protected_pinna"] <= 0).any():
        raise ValueError("interventions.protected_pinna must be positive.")
    if (clean["blue_carbon_tco2_yr"] <= 0).any():
        raise ValueError("interventions.blue_carbon_tco2_yr must be positive.")
    if (clean["duration_months"] <= 0).any():
        raise ValueError("interventions.duration_months must be positive.")

    valid_pkg_ids = set(clean["package_id"].astype(str).unique())
    prereqs = set(clean.loc[clean["requires_package_id"] != "", "requires_package_id"])
    unknown_prereqs = prereqs - valid_pkg_ids
    if unknown_prereqs:
        raise ValueError(
            f"interventions references unknown requires_package_id: {sorted(unknown_prereqs)}"
        )

    self_refs = clean["requires_package_id"] == clean["package_id"].astype(str)
    if self_refs.any():
        raise ValueError("interventions cannot reference itself in requires_package_id.")

    return clean


def load_stations(path: Path | None = None) -> pd.DataFrame:
    """Load and validate stations.csv."""
    target = path or (SYNTHETIC_DATA_DIR / "stations.csv")
    return validate_stations(pd.read_csv(target))


def load_habitats(
    path: Path | None = None,
    valid_station_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Load and validate habitats.geojson."""
    target = path or (SYNTHETIC_DATA_DIR / "habitats.geojson")
    with target.open("r", encoding="utf-8") as fh:
        payload = json.load(fh)
    return validate_habitats(payload, valid_station_ids=valid_station_ids)


def load_mooring_candidates(
    path: Path | None = None,
    valid_station_ids: set[str] | None = None,
) -> pd.DataFrame:
    """Load and validate mooring_candidates.csv."""
    target = path or (SYNTHETIC_DATA_DIR / "mooring_candidates.csv")
    return validate_mooring_candidates(pd.read_csv(target), valid_station_ids=valid_station_ids)


def load_interventions(
    path: Path | None = None,
    valid_station_ids: set[str] | None = None,
) -> pd.DataFrame:
    """Load and validate interventions.csv."""
    target = path or (SYNTHETIC_DATA_DIR / "interventions.csv")
    return validate_interventions(
        pd.read_csv(target, dtype={"requires_package_id": str}),
        valid_station_ids=valid_station_ids,
    )


def load_all_data(
    data_dir: Path | None = None,
    auto_generate: bool = True,
) -> LoadedDataset:
    """Load and cross-validate all four synthetic datasets."""
    target_dir = data_dir or SYNTHETIC_DATA_DIR
    required_files = (
        target_dir / "stations.csv",
        target_dir / "habitats.geojson",
        target_dir / "mooring_candidates.csv",
        target_dir / "interventions.csv",
    )
    if auto_generate and any(not p.exists() for p in required_files):
        generate_all_datasets(output_dir=target_dir, seed=DEFAULT_SEED)

    stations = load_stations(target_dir / "stations.csv")
    station_ids = set(stations["station_id"].astype(str).unique())

    habitats = load_habitats(target_dir / "habitats.geojson", valid_station_ids=station_ids)
    mooring_candidates = load_mooring_candidates(
        target_dir / "mooring_candidates.csv",
        valid_station_ids=station_ids,
    )
    interventions = load_interventions(
        target_dir / "interventions.csv",
        valid_station_ids=station_ids,
    )

    return LoadedDataset(
        stations=stations,
        habitats=habitats,
        mooring_candidates=mooring_candidates,
        interventions=interventions,
    )
