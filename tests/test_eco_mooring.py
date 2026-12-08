"""Unit tests for Module 2 (Eco-Mooring MCLP + min-spacing optimization engine)."""

from __future__ import annotations

import pandas as pd
import pytest

from src.config import SCIENTIFIC_CONSTANTS
from src.data.loader import load_all_data
from src.geo.spatial import haversine_distance_m
from src.models.eco_mooring import (
    DEFAULT_COVERAGE_RADIUS_M,
    DEFAULT_MIN_SPACING_M,
    DEFAULT_MOORING_BUDGET_TL,
    DEFAULT_MOORING_K_MAX,
    compute_station_demand_weights,
    solve_eco_mooring_mclp,
)
from src.models.mcdm import run_mcdm_analysis


def test_default_mclp_solution_optimality_and_kpis() -> None:
    """Default MCLP run solves cleanly and satisfies coverage, spacing, and KPI identities."""
    ds = load_all_data(auto_generate=False)
    res = solve_eco_mooring_mclp(ds.stations, ds.mooring_candidates)

    assert res.status == "Optimal"
    assert res.solve_time_s >= 0.0
    assert res.kpis.n_selected_buoys >= 1
    assert res.kpis.n_selected_buoys <= DEFAULT_MOORING_K_MAX
    assert res.kpis.total_cost_tl <= DEFAULT_MOORING_BUDGET_TL + 1e-6
    assert res.kpis.n_covered_stations >= 1
    assert res.kpis.protected_pinna_count > 0

    expected_filt = round(
        res.kpis.protected_pinna_count * SCIENTIFIC_CONSTANTS.pinna_filtration_m3_per_year,
        2,
    )
    assert res.kpis.saved_filtration_m3_yr == pytest.approx(expected_filt, abs=0.05)

    expected_prevented_filt = round(
        res.kpis.prevented_annual_pinna_loss
        * SCIENTIFIC_CONSTANTS.pinna_filtration_m3_per_year,
        2,
    )
    assert res.kpis.prevented_loss_filtration_m3_yr == pytest.approx(
        expected_prevented_filt, abs=0.5
    )

    # Verify every covered station actually has a selected buoy within R_coverage.
    st_map = ds.stations.set_index("station_id")
    sel_coords = res.selected_candidates[["candidate_id", "latitude", "longitude"]].to_dict(
        "records"
    )
    covered_rows = res.station_coverage.loc[res.station_coverage["is_covered"]]
    assert len(covered_rows) == res.kpis.n_covered_stations
    for _, st_row in covered_rows.iterrows():
        sid = str(st_row["station_id"])
        lat_s = float(st_map.loc[sid, "latitude"])
        lon_s = float(st_map.loc[sid, "longitude"])
        min_d = min(
            haversine_distance_m(lat_s, lon_s, float(c["latitude"]), float(c["longitude"]))
            for c in sel_coords
        )
        assert min_d <= DEFAULT_COVERAGE_RADIUS_M + 1e-6

    # Verify all selected buoys respect d_min spacing.
    for i in range(len(sel_coords)):
        for j in range(i + 1, len(sel_coords)):
            d = haversine_distance_m(
                float(sel_coords[i]["latitude"]),
                float(sel_coords[i]["longitude"]),
                float(sel_coords[j]["latitude"]),
                float(sel_coords[j]["longitude"]),
            )
            assert d >= DEFAULT_MIN_SPACING_M - 1e-6


def test_budget_constraint_strictly_enforced_and_monotonic() -> None:
    """Selected buoys stay within budget and objective grows monotonically with budget."""
    ds = load_all_data(auto_generate=False)
    budgets = [500_000.0, 1_500_000.0, 3_000_000.0, 6_000_000.0]
    objectives: list[float] = []

    for budget in budgets:
        res = solve_eco_mooring_mclp(
            ds.stations,
            ds.mooring_candidates,
            budget_tl=budget,
            k_max=30,
        )
        assert res.status == "Optimal"
        assert res.kpis.total_cost_tl <= budget + 1e-6
        assert float(res.selected_candidates["install_cost_tl"].sum()) == pytest.approx(
            res.kpis.total_cost_tl
        )
        objectives.append(res.objective_value)

    for prev_obj, next_obj in zip(objectives, objectives[1:]):
        assert next_obj >= prev_obj - 1e-6
    assert objectives[-1] > objectives[0]


def test_k_max_constraint_strictly_enforced() -> None:
    """Cardinality cap K_max restricts selected buoy count even under generous budget."""
    ds = load_all_data(auto_generate=False)
    for k_cap in (1, 3, 7, 12):
        res = solve_eco_mooring_mclp(
            ds.stations,
            ds.mooring_candidates,
            budget_tl=20_000_000.0,
            k_max=k_cap,
        )
        assert res.status == "Optimal"
        assert res.kpis.n_selected_buoys <= k_cap
        assert len(res.selected_candidates) == res.kpis.n_selected_buoys


def test_min_spacing_conflict_constraint_prevents_close_pair() -> None:
    """Minimum spacing d_min blocks close candidate pairs while relaxed d_min allows both."""
    # Controlled 2-station synthetic test where MC-A covers both ST-1/ST-2 only weakly?
    # Better: MC-1 covers ST-1, MC-2 covers ST-2, and MC-1/MC-2 are ~60 m apart.
    stations = pd.DataFrame(
        [
            {
                "station_id": "ST-A",
                "station_name": "Station A",
                "region": "erdek_bay",
                "latitude": 40.4400,
                "longitude": 27.7700,
                "pinna_count": 100,
                "anthropogenic_mortality_risk": 0.25,
                "seagrass_area_m2": 5000.0,
                "blue_carbon_tco2_yr": 2.0,
            },
            {
                "station_id": "ST-B",
                "station_name": "Station B",
                "region": "erdek_bay",
                "latitude": 40.4436,
                "longitude": 27.7700,
                "pinna_count": 90,
                "anthropogenic_mortality_risk": 0.25,
                "seagrass_area_m2": 4500.0,
                "blue_carbon_tco2_yr": 1.8,
            },
        ]
    )
    # Distance between ST-A and ST-B is ~400 m.
    # Place MC-1 and MC-2 ~60 m apart near the midpoint (within 250 m of ST-A and ST-B respectively,
    # while >250 m from the opposite station).
    candidates = pd.DataFrame(
        [
            {
                "candidate_id": "MC-1",
                "nearest_station_id": "ST-A",
                "region": "erdek_bay",
                "latitude": 40.44150,  # ~167 m north of ST-A, ~233 m south of ST-B? Wait: make >250m
                "longitude": 27.7700,
                "depth_m": 5.0,
                "install_cost_tl": 220_000.0,
                "boat_capacity": 2,
            },
            {
                "candidate_id": "MC-2",
                "nearest_station_id": "ST-B",
                "region": "erdek_bay",
                "latitude": 40.44205,  # ~61 m north of MC-1
                "longitude": 27.7700,
                "depth_m": 5.0,
                "install_cost_tl": 220_000.0,
                "boat_capacity": 2,
            },
        ]
    )
    # Adjust ST-B slightly north so ST-A <-> MC-2 > 250 m and ST-B <-> MC-1 > 250 m,
    # while ST-A <-> MC-1 <= 250 m and ST-B <-> MC-2 <= 250 m.
    # 0.0020 deg lat ~= 222 m; 0.0025 deg lat ~= 278 m.
    stations.loc[1, "latitude"] = 40.4440  # ~444 m north of ST-A
    candidates.loc[0, "latitude"] = 40.44165  # ~183 m from ST-A, ~261 m from ST-B
    candidates.loc[1, "latitude"] = 40.44220  # ~244 m from ST-A? Wait: 0.0022*111132 = 244 m.
    # Make ST-A at 40.4400, ST-B at 40.4446 (~511 m apart)
    # MC-1 at 40.4420 (~222 m from ST-A, ~289 m from ST-B)
    # MC-2 at 40.44255 (~283 m from ST-A, ~228 m from ST-B; ~61 m from MC-1)
    stations.loc[1, "latitude"] = 40.4446
    candidates.loc[0, "latitude"] = 40.44200
    candidates.loc[1, "latitude"] = 40.44255

    # With d_min=80 m, MC-1 and MC-2 conflict -> at most 1 buoy and 1 station covered.
    strict_res = solve_eco_mooring_mclp(
        stations,
        candidates,
        budget_tl=1_000_000.0,
        k_max=5,
        coverage_radius_m=250.0,
        min_spacing_m=80.0,
    )
    assert strict_res.kpis.n_selected_buoys == 1
    assert strict_res.kpis.n_covered_stations == 1
    assert len(strict_res.conflict_pairs) == 1

    # With d_min=50 m, MC-1 and MC-2 do not conflict -> both buoys selected, both stations covered.
    relaxed_res = solve_eco_mooring_mclp(
        stations,
        candidates,
        budget_tl=1_000_000.0,
        k_max=5,
        coverage_radius_m=250.0,
        min_spacing_m=50.0,
    )
    assert relaxed_res.kpis.n_selected_buoys == 2
    assert relaxed_res.kpis.n_covered_stations == 2
    assert len(relaxed_res.conflict_pairs) == 0

    # Also verify on full Marmara dataset with a large spacing threshold (2,500 m).
    ds = load_all_data(auto_generate=False)
    wide_res = solve_eco_mooring_mclp(
        ds.stations,
        ds.mooring_candidates,
        budget_tl=20_000_000.0,
        k_max=32,
        min_spacing_m=2500.0,
    )
    sel = wide_res.selected_candidates[["latitude", "longitude"]].to_numpy(dtype=float)
    for i in range(len(sel)):
        for j in range(i + 1, len(sel)):
            d = haversine_distance_m(sel[i, 0], sel[i, 1], sel[j, 0], sel[j, 1])
            assert d >= 2500.0 - 1e-6


def test_coverage_radius_controls_reach() -> None:
    """Expanding coverage_radius_m allows equal or greater station coverage."""
    ds = load_all_data(auto_generate=False)
    tight_res = solve_eco_mooring_mclp(
        ds.stations,
        ds.mooring_candidates,
        budget_tl=3_000_000.0,
        k_max=10,
        coverage_radius_m=100.0,
    )
    wide_res = solve_eco_mooring_mclp(
        ds.stations,
        ds.mooring_candidates,
        budget_tl=3_000_000.0,
        k_max=10,
        coverage_radius_m=1000.0,
    )
    assert wide_res.kpis.n_covered_stations >= tight_res.kpis.n_covered_stations
    assert wide_res.objective_value >= tight_res.objective_value - 1e-6


def test_zero_budget_and_zero_k_max_trivial_feasible() -> None:
    """Zero budget or zero K_max returns Optimal with zero buoys and zero KPIs."""
    ds = load_all_data(auto_generate=False)

    res_zero_b = solve_eco_mooring_mclp(
        ds.stations, ds.mooring_candidates, budget_tl=0.0, k_max=15
    )
    assert res_zero_b.status == "Optimal"
    assert res_zero_b.kpis.n_selected_buoys == 0
    assert res_zero_b.kpis.n_covered_stations == 0
    assert res_zero_b.kpis.total_cost_tl == 0.0
    assert res_zero_b.kpis.budget_utilization_pct == 0.0
    assert res_zero_b.kpis.saved_filtration_m3_yr == 0.0
    assert res_zero_b.selected_candidates.empty

    res_zero_k = solve_eco_mooring_mclp(
        ds.stations, ds.mooring_candidates, budget_tl=3_000_000.0, k_max=0
    )
    assert res_zero_k.status == "Optimal"
    assert res_zero_k.kpis.n_selected_buoys == 0
    assert res_zero_k.kpis.n_covered_stations == 0


def test_weight_modes_and_mcdm_integration() -> None:
    """All three demand weight modes work, including MCDM priority_score integration."""
    ds = load_all_data(auto_generate=False)
    mcdm_res = run_mcdm_analysis(ds.stations, ahp_preset="balanced")

    res_risk = solve_eco_mooring_mclp(
        ds.stations, ds.mooring_candidates, weight_mode="risk_weighted_pinna"
    )
    res_count = solve_eco_mooring_mclp(
        ds.stations, ds.mooring_candidates, weight_mode="pinna_count"
    )
    res_mcdm = solve_eco_mooring_mclp(
        mcdm_res.scored_stations, ds.mooring_candidates, weight_mode="mcdm_priority"
    )

    assert res_risk.status == "Optimal"
    assert res_count.status == "Optimal"
    assert res_mcdm.status == "Optimal"
    assert res_count.objective_value == pytest.approx(float(res_count.kpis.protected_pinna_count))

    with pytest.raises(ValueError, match="priority_score"):
        compute_station_demand_weights(ds.stations, weight_mode="mcdm_priority")


def test_invalid_parameters_raise_value_error() -> None:
    """Negative limits, zero radius, unknown mode, or empty frames raise ValueError."""
    ds = load_all_data(auto_generate=False)

    with pytest.raises(ValueError, match="empty"):
        solve_eco_mooring_mclp(ds.stations.iloc[0:0], ds.mooring_candidates)

    with pytest.raises(ValueError, match="empty"):
        solve_eco_mooring_mclp(ds.stations, ds.mooring_candidates.iloc[0:0])

    with pytest.raises(ValueError, match="budget_tl"):
        solve_eco_mooring_mclp(ds.stations, ds.mooring_candidates, budget_tl=-100.0)

    with pytest.raises(ValueError, match="k_max"):
        solve_eco_mooring_mclp(ds.stations, ds.mooring_candidates, k_max=-1)

    with pytest.raises(ValueError, match="coverage_radius_m"):
        solve_eco_mooring_mclp(ds.stations, ds.mooring_candidates, coverage_radius_m=0.0)

    with pytest.raises(ValueError, match="min_spacing_m"):
        solve_eco_mooring_mclp(ds.stations, ds.mooring_candidates, min_spacing_m=-5.0)

    with pytest.raises(ValueError, match="weight_mode"):
        solve_eco_mooring_mclp(ds.stations, ds.mooring_candidates, weight_mode="invalid_mode")
