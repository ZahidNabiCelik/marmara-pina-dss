"""Unit tests for synthetic Sea of Marmara data generation and validation."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from shapely.geometry import shape

from src.config import DEFAULT_SEED, SCIENTIFIC_CONSTANTS
from src.data.generator import generate_all_datasets
from src.data.loader import (
    load_all_data,
    validate_interventions,
    validate_stations,
)


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute Haversine great-circle distance in meters."""
    r_earth = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r_earth * math.asin(math.sqrt(a))


def test_determinism() -> None:
    """Generating twice with the same seed yields identical tables and GeoJSON."""
    ds1 = generate_all_datasets(output_dir=None, seed=DEFAULT_SEED)
    ds2 = generate_all_datasets(output_dir=None, seed=DEFAULT_SEED)

    pd.testing.assert_frame_equal(ds1.stations, ds2.stations)
    pd.testing.assert_frame_equal(ds1.mooring_candidates, ds2.mooring_candidates)
    pd.testing.assert_frame_equal(ds1.interventions, ds2.interventions)
    assert ds1.habitats == ds2.habitats


def test_disk_roundtrip_and_loader(tmp_path: Path) -> None:
    """Datasets written to disk reload cleanly through load_all_data."""
    generate_all_datasets(output_dir=tmp_path, seed=DEFAULT_SEED)
    loaded = load_all_data(data_dir=tmp_path, auto_generate=False)

    assert len(loaded.stations) == 32
    assert len(loaded.habitats["features"]) == 32
    assert len(loaded.mooring_candidates) >= 64
    assert len(loaded.interventions) == 41


def test_marmara_geographic_bounds() -> None:
    """All stations and candidate moorings sit within Sea of Marmara bounds."""
    ds = generate_all_datasets(output_dir=None, seed=DEFAULT_SEED)
    lat_min, lat_max = SCIENTIFIC_CONSTANTS.marmara_lat_bounds
    lon_min, lon_max = SCIENTIFIC_CONSTANTS.marmara_lon_bounds

    assert ds.stations["latitude"].between(lat_min, lat_max).all()
    assert ds.stations["longitude"].between(lon_min, lon_max).all()
    assert ds.mooring_candidates["latitude"].between(lat_min, lat_max).all()
    assert ds.mooring_candidates["longitude"].between(lon_min, lon_max).all()


def test_scientific_calibration_seagrass_pinna_share() -> None:
    """Share of Pinna nobilis inside seagrass habitats matches ~84.4% literature target."""
    ds = generate_all_datasets(output_dir=None, seed=DEFAULT_SEED)
    df = ds.stations
    seagrass_pinna = df.loc[df["dominant_seagrass"] != "bare_sand", "pinna_count"].sum()
    total_pinna = df["pinna_count"].sum()
    share = seagrass_pinna / total_pinna
    assert 0.82 <= share <= 0.87


def test_scientific_calibration_erdek_bay() -> None:
    """Erdek Bay reflects ~57% juvenile ratio and exceeds 330 tagged baseline."""
    ds = generate_all_datasets(output_dir=None, seed=DEFAULT_SEED)
    erdek = ds.stations.loc[ds.stations["region"] == "erdek_bay"]

    total_erdek_pinna = int(erdek["pinna_count"].sum())
    weighted_juvenile = float(
        np.average(erdek["juvenile_ratio"], weights=erdek["pinna_count"])
    )
    assert total_erdek_pinna >= SCIENTIFIC_CONSTANTS.erdek_tagged_baseline
    assert 0.54 <= weighted_juvenile <= 0.60


def test_scientific_calibration_tuzla_pockets() -> None:
    """Tuzla Coast reflects 50-100 m2 Cymodocea nodosa pockets under high pressure."""
    ds = generate_all_datasets(output_dir=None, seed=DEFAULT_SEED)
    tuzla = ds.stations.loc[ds.stations["region"] == "tuzla_coast"]

    assert (tuzla["dominant_seagrass"] == "cymodocea_nodosa").all()
    assert tuzla["seagrass_area_m2"].between(50.0, 100.0).all()
    assert (tuzla["pinna_count"] > 0).all()
    assert (tuzla["anchoring_pressure_idx"] >= 70.0).all()


def test_scientific_calibration_depths_and_mortality() -> None:
    """Seagrass depth stays <= 8.5 m and anthropogenic mortality stays in 0.05..0.35."""
    ds = generate_all_datasets(output_dir=None, seed=DEFAULT_SEED)
    df = ds.stations
    seagrass = df.loc[df["dominant_seagrass"] != "bare_sand"]

    assert (seagrass["depth_m"] <= SCIENTIFIC_CONSTANTS.seagrass_max_depth_m).all()
    assert df["anthropogenic_mortality_risk"].between(0.05, 0.35).all()


def test_geojson_polygon_validity() -> None:
    """All 32 GeoJSON features convert to valid non-empty Shapely Polygons."""
    ds = generate_all_datasets(output_dir=None, seed=DEFAULT_SEED)
    station_ids = set(ds.stations["station_id"])
    feature_station_ids: set[str] = set()

    for feat in ds.habitats["features"]:
        geom = shape(feat["geometry"])
        assert geom.is_valid
        assert geom.area > 0.0
        feature_station_ids.add(str(feat["properties"]["station_id"]))

    assert feature_station_ids == station_ids


def test_mooring_candidates_spatial_properties() -> None:
    """Every station has a nearby candidate and conflicting pairs (<80 m) exist."""
    ds = generate_all_datasets(output_dir=None, seed=DEFAULT_SEED)
    stations = ds.stations
    candidates = ds.mooring_candidates

    for _, st in stations.iterrows():
        local_cands = candidates.loc[candidates["nearest_station_id"] == st["station_id"]]
        assert not local_cands.empty
        min_dist = min(
            _haversine_m(
                float(st["latitude"]),
                float(st["longitude"]),
                float(c["latitude"]),
                float(c["longitude"]),
            )
            for _, c in local_cands.iterrows()
        )
        assert min_dist <= 250.0

    # Verify at least several candidate pairs fall below 80 m conflict spacing
    conflict_pairs = 0
    cand_records = candidates[["latitude", "longitude"]].to_numpy()
    for i in range(len(cand_records)):
        for j in range(i + 1, len(cand_records)):
            d = _haversine_m(
                float(cand_records[i, 0]),
                float(cand_records[i, 1]),
                float(cand_records[j, 0]),
                float(cand_records[j, 1]),
            )
            if d < 80.0:
                conflict_pairs += 1
    assert conflict_pairs >= len(stations)


def test_interventions_structure_and_dependencies() -> None:
    """Seagrass restoration requires same-region monitoring and expanded tiers exist."""
    ds = generate_all_datasets(output_dir=None, seed=DEFAULT_SEED)
    inv = ds.interventions
    by_id = inv.set_index("package_id")

    restoration = inv.loc[inv["intervention_type"] == "seagrass_restoration"]
    assert len(restoration) == 9
    for _, row in restoration.iterrows():
        req_id = str(row["requires_package_id"])
        assert req_id != ""
        req_row = by_id.loc[req_id]
        assert req_row["intervention_type"] == "monitoring"
        assert req_row["region"] == row["region"]

    expanded = inv.loc[inv["scale_tier"] == "expanded"]
    assert expanded["region"].nunique() >= 4


def test_loader_rejects_invalid_schema() -> None:
    """Validation helpers raise ValueError on malformed inputs."""
    ds = generate_all_datasets(output_dir=None, seed=DEFAULT_SEED)

    with pytest.raises(ValueError, match="missing required columns"):
        validate_stations(ds.stations.drop(columns=["pinna_count"]))

    bad_ratio = ds.stations.copy()
    bad_ratio.loc[0, "juvenile_ratio"] = 1.25
    with pytest.raises(ValueError, match="juvenile_ratio"):
        validate_stations(bad_ratio)

    bad_species = ds.stations.copy()
    bad_species.loc[0, "dominant_seagrass"] = "kelp_forest"
    with pytest.raises(ValueError, match="dominant_seagrass"):
        validate_stations(bad_species)

    bad_prereq = ds.interventions.copy()
    bad_prereq.loc[0, "requires_package_id"] = "PKG-999"
    with pytest.raises(ValueError, match="requires_package_id"):
        validate_interventions(bad_prereq)
