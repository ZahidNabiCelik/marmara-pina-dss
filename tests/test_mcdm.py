"""Unit tests for spatial utilities and Module 1 (AHP + TOPSIS MCDM) engine."""

from __future__ import annotations

import math

import numpy as np
import pytest

from src.config import APPROX_EUR_TO_TL, UNIT_COST_ASSUMPTIONS
from src.data.loader import load_all_data
from src.geo.spatial import (
    build_conflict_pairs,
    build_coverage_map,
    haversine_distance_m,
    haversine_distance_matrix,
    local_meters_to_wgs84,
    point_buffer_wgs84,
    polygon_area_m2,
    wgs84_to_local_meters,
)
from src.models.mcdm import (
    AHP_PRESETS,
    CONSERVATION_CLASSES,
    CRITERIA_ORDER,
    compute_ahp_weights,
    compute_rank_stability,
    normalize_weights,
    run_mcdm_analysis,
    run_weight_sensitivity,
)


def test_config_eur_rate_updated() -> None:
    """APPROX_EUR_TO_TL reflects December 2026 reference (~55.5) and converts cleanly."""
    assert APPROX_EUR_TO_TL == pytest.approx(55.5)
    eco_unit = next(item for item in UNIT_COST_ASSUMPTIONS if item.code == "eco_mooring_unit")
    assert eco_unit.approx_eur == pytest.approx(round(eco_unit.unit_cost_tl / 55.5, 0))


def test_haversine_scalar_and_matrix_consistency() -> None:
    """Haversine scalar and vectorized matrix computations agree and match Marmara scale."""
    ds = load_all_data(auto_generate=False)
    st = ds.stations.set_index("station_id")

    erdek = st.loc["ST-01", ["latitude", "longitude"]].to_numpy(dtype=float)
    tuzla = st.loc["ST-21", ["latitude", "longitude"]].to_numpy(dtype=float)

    assert haversine_distance_m(float(erdek[0]), float(erdek[1]), float(erdek[0]), float(erdek[1])) == pytest.approx(0.0)
    d_et = haversine_distance_m(float(erdek[0]), float(erdek[1]), float(tuzla[0]), float(tuzla[1]))
    d_te = haversine_distance_m(float(tuzla[0]), float(tuzla[1]), float(erdek[0]), float(erdek[1]))
    assert d_et == pytest.approx(d_te)
    assert 125_000.0 <= d_et <= 150_000.0

    coords = ds.stations[["latitude", "longitude"]].to_numpy(dtype=float)
    mat = haversine_distance_matrix(coords[:5], coords[:5])
    assert mat.shape == (5, 5)
    assert np.allclose(np.diag(mat), 0.0)
    for i in range(5):
        for j in range(5):
            scalar_d = haversine_distance_m(
                float(coords[i, 0]), float(coords[i, 1]),
                float(coords[j, 0]), float(coords[j, 1]),
            )
            assert mat[i, j] == pytest.approx(scalar_d, rel=1e-9)

    xm, ym = wgs84_to_local_meters(float(erdek[1]), float(erdek[0]))
    lon_rt, lat_rt = local_meters_to_wgs84(xm, ym)
    assert lon_rt == pytest.approx(float(erdek[1]), abs=1e-7)
    assert lat_rt == pytest.approx(float(erdek[0]), abs=1e-7)


def test_shapely_local_projection_area_and_buffer() -> None:
    """Local metric projection recovers GeoJSON seagrass area and circular buffer area within 2%."""
    ds = load_all_data(auto_generate=False)
    for feat in ds.habitats["features"]:
        expected_area = float(feat["properties"]["area_m2"])
        if expected_area > 0.0:
            computed = polygon_area_m2(feat)
            assert computed == pytest.approx(expected_area, rel=0.02)

    buf = point_buffer_wgs84(lat=40.443, lon=27.772, radius_m=250.0)
    assert buf.is_valid
    buf_area = polygon_area_m2(buf)
    assert buf_area == pytest.approx(math.pi * 250.0 ** 2, rel=0.02)


def test_spatial_coverage_and_conflicts() -> None:
    """Coverage map covers all 32 stations at 250 m and conflict pairs exist below 80 m."""
    ds = load_all_data(auto_generate=False)
    coverage = build_coverage_map(ds.stations, ds.mooring_candidates, radius_m=250.0)
    assert len(coverage) == 32
    assert all(len(cands) >= 1 for cands in coverage.values())

    conflicts = build_conflict_pairs(ds.mooring_candidates, min_spacing_m=80.0)
    assert len(conflicts) >= 32
    assert all(a < b for a, b in conflicts)


def test_ahp_presets_are_consistent() -> None:
    """All AHP presets yield weights summing to 1.0 with CR < 0.10."""
    for preset_name, matrix in AHP_PRESETS.items():
        res = compute_ahp_weights(matrix, CRITERIA_ORDER)
        assert set(res.weights.keys()) == set(CRITERIA_ORDER)
        assert sum(res.weights.values()) == pytest.approx(1.0, abs=1e-6)
        assert all(w > 0.0 for w in res.weights.values())
        assert res.cr < 0.10, f"Preset {preset_name} had CR={res.cr}"
        assert res.is_consistent is True


def test_ahp_detects_inconsistent_matrix_and_invalid_inputs() -> None:
    """Inconsistent AHP matrix fails CR < 0.10 and malformed matrices raise ValueError."""
    # Deliberately circular inconsistent pairwise judgments: A >> B, B >> C, C >> A
    inconsistent_mat = [
        [1.0, 9.0, 1.0 / 9.0, 1.0],
        [1.0 / 9.0, 1.0, 9.0, 1.0],
        [9.0, 1.0 / 9.0, 1.0, 1.0],
        [1.0, 1.0, 1.0, 1.0],
    ]
    res = compute_ahp_weights(inconsistent_mat, CRITERIA_ORDER)
    assert res.cr >= 0.10
    assert res.is_consistent is False

    with pytest.raises(ValueError, match="shape"):
        compute_ahp_weights([[1.0, 2.0], [0.5, 1.0]], CRITERIA_ORDER)

    with pytest.raises(ValueError, match="reciprocity"):
        compute_ahp_weights(
            [
                [1.0, 3.0, 1.0, 1.0],
                [3.0, 1.0, 1.0, 1.0],
                [1.0, 1.0, 1.0, 1.0],
                [1.0, 1.0, 1.0, 1.0],
            ],
            CRITERIA_ORDER,
        )

    with pytest.raises(ValueError, match="strictly positive"):
        compute_ahp_weights(
            [
                [1.0, -2.0, 1.0, 1.0],
                [-0.5, 1.0, 1.0, 1.0],
                [1.0, 1.0, 1.0, 1.0],
                [1.0, 1.0, 1.0, 1.0],
            ],
            CRITERIA_ORDER,
        )


def test_normalize_weights_validation() -> None:
    """Slider weights normalize cleanly to 1.0 and invalid weights raise ValueError."""
    norm = normalize_weights(
        {
            "habitat_area_continuity": 40.0,
            "juvenile_ratio": 20.0,
            "blue_carbon": 10.0,
            "anchoring_pressure": 30.0,
        }
    )
    assert sum(norm.values()) == pytest.approx(1.0)
    assert norm["habitat_area_continuity"] == pytest.approx(0.4)

    with pytest.raises(ValueError, match="non-negative"):
        normalize_weights({c: -0.1 for c in CRITERIA_ORDER})

    with pytest.raises(ValueError, match="strictly positive"):
        normalize_weights({c: 0.0 for c in CRITERIA_ORDER})


def test_topsis_scores_bounds_and_ranks() -> None:
    """TOPSIS priority and ecological scores sit in [0, 1] with consecutive ranks 1..32."""
    ds = load_all_data(auto_generate=False)
    res = run_mcdm_analysis(ds.stations, ahp_preset="balanced")
    df = res.scored_stations

    assert len(df) == 32
    assert df["priority_score"].between(0.0, 1.0).all()
    assert df["ecological_value_score"].between(0.0, 1.0).all()
    assert df["pressure_score"].between(0.0, 1.0).all()
    assert df["rank"].tolist() == list(range(1, 33))
    assert df["priority_score"].is_monotonic_decreasing


def test_default_four_class_coverage_and_domain_sanity() -> None:
    """Default balanced run populates all 4 TURMEPA-MCBU classes sensibly."""
    ds = load_all_data(auto_generate=False)
    res = run_mcdm_analysis(ds.stations, ahp_preset="balanced")
    df = res.scored_stations.set_index("station_id")

    counts = df["conservation_class"].value_counts()
    for cls_name in CONSERVATION_CLASSES:
        assert counts.get(cls_name, 0) >= 3, f"Class {cls_name} under-populated: {counts.to_dict()}"

    assert df.loc["ST-11", "conservation_class"] == "absolute_protection"
    assert df.loc["ST-01", "conservation_class"] == "critical_intervention"
    assert df.loc["ST-21", "conservation_class"] == "restoration_priority"


def test_weight_sensitivity_changes_rankings_and_classes() -> None:
    """Sweeping anchoring_pressure weight alters rankings and increases critical interventions."""
    ds = load_all_data(auto_generate=False)
    grid = [0.05, 0.20, 0.35, 0.50, 0.65]
    sens = run_weight_sensitivity(ds.stations, target_criterion="anchoring_pressure", weight_grid=grid)
    stability = compute_rank_stability(sens)

    assert len(sens) == 32 * len(grid)
    assert sens["priority_score"].between(0.0, 1.0).all()
    assert int(stability["rank_range"].max()) >= 3

    low_crit = int(
        (sens.loc[sens["criterion_weight"] == 0.05, "conservation_class"] == "critical_intervention").sum()
    )
    high_crit = int(
        (sens.loc[sens["criterion_weight"] == 0.65, "conservation_class"] == "critical_intervention").sum()
    )
    assert high_crit >= low_crit
