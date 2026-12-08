"""Unit tests for Module 3 (Multi-Objective Portfolio & Pareto Frontier Engine)."""

from __future__ import annotations

import pandas as pd
import pytest

from src.config import SCIENTIFIC_CONSTANTS
from src.data.loader import load_all_data
from src.models.portfolio import (
    DEFAULT_PORTFOLIO_BUDGET_TL,
    compute_budget_impact_curve,
    compute_pareto_frontier,
    is_pareto_nondominated,
    solve_portfolio_weighted,
)


def _assert_portfolio_constraints_hold(
    selected_df: pd.DataFrame,
    budget_tl: float,
    enforce_prerequisites: bool,
    enforce_region_type_exclusivity: bool,
) -> None:
    """Assert budget, region-type uniqueness, and prerequisite rules on a selected portfolio."""
    if selected_df.empty:
        return

    assert float(selected_df["cost_tl"].sum()) <= budget_tl + 1e-6
    selected_ids = set(selected_df["package_id"].astype(str))

    if enforce_region_type_exclusivity:
        counts = selected_df.groupby(["region", "intervention_type"]).size()
        assert (counts <= 1).all(), f"Region-type exclusivity violated: {counts.to_dict()}"

    if enforce_prerequisites:
        reqs = selected_df["requires_package_id"].fillna("").astype(str).str.strip()
        for req_id in reqs:
            if req_id:
                assert req_id in selected_ids, f"Missing prerequisite package: {req_id}"


def test_default_weighted_portfolio_optimality_and_kpis() -> None:
    """Default 8M TL balanced portfolio solves optimally with coherent TL and ecological KPIs."""
    ds = load_all_data(auto_generate=False)
    res = solve_portfolio_weighted(ds.interventions)

    assert res.status == "Optimal"
    assert res.solve_time_s >= 0.0
    assert res.n_packages >= 1
    assert res.total_cost_tl <= DEFAULT_PORTFOLIO_BUDGET_TL + 1e-6
    assert res.remaining_budget_tl == pytest.approx(
        DEFAULT_PORTFOLIO_BUDGET_TL - res.total_cost_tl, abs=0.05
    )
    assert res.total_protected_pinna > 0
    assert res.total_blue_carbon_tco2_yr > 0.0
    assert res.saved_filtration_m3_yr == pytest.approx(
        res.total_protected_pinna * SCIENTIFIC_CONSTANTS.pinna_filtration_m3_per_year,
        abs=0.05,
    )
    assert 0.0 <= res.normalized_pinna_score <= 1.0
    assert 0.0 <= res.normalized_carbon_score <= 1.0
    assert 0.0 <= res.composite_score <= 1.0
    assert sum(res.cost_by_type.values()) == pytest.approx(res.total_cost_tl, abs=1.0)
    assert sum(res.cost_by_region.values()) == pytest.approx(res.total_cost_tl, abs=1.0)

    _assert_portfolio_constraints_hold(
        res.selected_packages,
        budget_tl=DEFAULT_PORTFOLIO_BUDGET_TL,
        enforce_prerequisites=True,
        enforce_region_type_exclusivity=True,
    )


def test_budget_constraint_and_zero_budget() -> None:
    """Zero budget produces an empty feasible portfolio and positive budgets stay within limit."""
    ds = load_all_data(auto_generate=False)

    zero_res = solve_portfolio_weighted(ds.interventions, budget_tl=0.0)
    assert zero_res.status == "Optimal"
    assert zero_res.n_packages == 0
    assert zero_res.total_cost_tl == 0.0
    assert zero_res.budget_utilization_pct == 0.0
    assert zero_res.total_protected_pinna == 0
    assert zero_res.total_blue_carbon_tco2_yr == 0.0

    tight_res = solve_portfolio_weighted(ds.interventions, budget_tl=1_500_000.0)
    assert tight_res.status == "Optimal"
    assert tight_res.total_cost_tl <= 1_500_000.0 + 1e-6
    assert tight_res.n_packages >= 1


def test_region_type_mutual_exclusivity() -> None:
    """Standard and expanded eco_mooring tiers in the same region are mutually exclusive."""
    ds = load_all_data(auto_generate=False)

    # Under massive 50M TL budget, exclusivity keeps at most 1 package per (region, type) (<= 36 total).
    excl_on = solve_portfolio_weighted(
        ds.interventions,
        budget_tl=50_000_000.0,
        lambda_pinna=0.5,
        enforce_region_type_exclusivity=True,
    )
    _assert_portfolio_constraints_hold(
        excl_on.selected_packages,
        budget_tl=50_000_000.0,
        enforce_prerequisites=True,
        enforce_region_type_exclusivity=True,
    )
    assert excl_on.n_packages == 36
    eco_counts = (
        excl_on.selected_packages.loc[
            excl_on.selected_packages["intervention_type"] == "eco_mooring"
        ]
        .groupby("region")
        .size()
    )
    assert (eco_counts == 1).all()

    # Disabling exclusivity allows selecting both standard and expanded eco_mooring packages (41 total).
    excl_off = solve_portfolio_weighted(
        ds.interventions,
        budget_tl=50_000_000.0,
        lambda_pinna=0.5,
        enforce_region_type_exclusivity=False,
    )
    assert excl_off.n_packages == 41


def test_prerequisite_constraint_toggle_on_and_off() -> None:
    """Toggling prerequisites prevents orphan restoration when ON and allows it when OFF."""
    # 1. Controlled micro-dataset where restoration alone fits in budget, but mon + rest exceeds budget.
    micro = pd.DataFrame(
        [
            {
                "package_id": "MON-1",
                "region": "erdek_bay",
                "station_id": "ST-01",
                "intervention_type": "monitoring",
                "scale_tier": "standard",
                "cost_tl": 450_000.0,
                "protected_pinna": 20,
                "blue_carbon_tco2_yr": 1.0,
                "duration_months": 12,
                "requires_package_id": "",
            },
            {
                "package_id": "REST-1",
                "region": "erdek_bay",
                "station_id": "ST-01",
                "intervention_type": "seagrass_restoration",
                "scale_tier": "standard",
                "cost_tl": 950_000.0,
                "protected_pinna": 40,
                "blue_carbon_tco2_yr": 12.0,
                "duration_months": 24,
                "requires_package_id": "MON-1",
            },
        ]
    )

    on_res = solve_portfolio_weighted(
        micro, budget_tl=1_000_000.0, lambda_pinna=0.0, enforce_prerequisites=True
    )
    assert on_res.selected_package_ids == ["MON-1"]

    off_res = solve_portfolio_weighted(
        micro, budget_tl=1_000_000.0, lambda_pinna=0.0, enforce_prerequisites=False
    )
    assert off_res.selected_package_ids == ["REST-1"]

    # 2. Verify on real Marmara dataset across budgets: ON never selects orphan restoration.
    ds = load_all_data(auto_generate=False)
    for budget in (3_000_000.0, 5_000_000.0, 8_000_000.0):
        real_on = solve_portfolio_weighted(
            ds.interventions,
            budget_tl=budget,
            lambda_pinna=0.0,
            enforce_prerequisites=True,
        )
        _assert_portfolio_constraints_hold(
            real_on.selected_packages,
            budget_tl=budget,
            enforce_prerequisites=True,
            enforce_region_type_exclusivity=True,
        )


def test_lambda_extremes_shift_objectives() -> None:
    """lambda_pinna=1 favors Pinna protection while lambda_pinna=0 favors Blue Carbon."""
    ds = load_all_data(auto_generate=False)
    pinna_focus = solve_portfolio_weighted(
        ds.interventions, budget_tl=8_000_000.0, lambda_pinna=1.0
    )
    carbon_focus = solve_portfolio_weighted(
        ds.interventions, budget_tl=8_000_000.0, lambda_pinna=0.0
    )

    assert pinna_focus.total_protected_pinna > carbon_focus.total_protected_pinna
    assert carbon_focus.total_blue_carbon_tco2_yr > pinna_focus.total_blue_carbon_tco2_yr
    assert pinna_focus.normalized_pinna_score == pytest.approx(1.0)
    assert carbon_focus.normalized_carbon_score == pytest.approx(1.0)


def test_pareto_frontier_nondominance_and_constraints() -> None:
    """Epsilon-constraint Pareto frontier is strictly non-dominated and matches anchors."""
    ds = load_all_data(auto_generate=False)
    pareto = compute_pareto_frontier(
        ds.interventions,
        budget_tl=DEFAULT_PORTFOLIO_BUDGET_TL,
        n_points=15,
        enforce_prerequisites=True,
    )

    pts = pareto.points_df
    assert len(pts) >= 5
    pairs = list(zip(pts["protected_pinna"], pts["blue_carbon_tco2_yr"]))
    assert is_pareto_nondominated(pairs)

    # Sorted by Pinna descending -> Blue Carbon must strictly increase.
    assert pts["protected_pinna"].is_monotonic_decreasing
    assert pts["blue_carbon_tco2_yr"].is_monotonic_increasing

    # Endpoints match single-objective lexicographic solves.
    pinna_ext = solve_portfolio_weighted(
        ds.interventions, budget_tl=DEFAULT_PORTFOLIO_BUDGET_TL, lambda_pinna=1.0
    )
    carbon_ext = solve_portfolio_weighted(
        ds.interventions, budget_tl=DEFAULT_PORTFOLIO_BUDGET_TL, lambda_pinna=0.0
    )
    assert int(pts.iloc[0]["protected_pinna"]) == pinna_ext.total_protected_pinna
    assert float(pts.iloc[-1]["blue_carbon_tco2_yr"]) == pytest.approx(
        carbon_ext.total_blue_carbon_tco2_yr, abs=1e-4
    )

    for portfolio in pareto.portfolios:
        _assert_portfolio_constraints_hold(
            portfolio.selected_packages,
            budget_tl=DEFAULT_PORTFOLIO_BUDGET_TL,
            enforce_prerequisites=True,
            enforce_region_type_exclusivity=True,
        )


def test_pareto_finds_unsupported_interior_solution() -> None:
    """Epsilon-constraint recovers a non-convex interior portfolio unreachable by weighted sums."""
    nonconvex = pd.DataFrame(
        [
            {
                "package_id": "P-A",
                "region": "erdek_bay",
                "station_id": "ST-01",
                "intervention_type": "eco_mooring",
                "scale_tier": "standard",
                "cost_tl": 1_000_000.0,
                "protected_pinna": 100,
                "blue_carbon_tco2_yr": 0.0,
                "duration_months": 12,
                "requires_package_id": "",
            },
            {
                "package_id": "P-B",
                "region": "kapidag_peninsula",
                "station_id": "ST-07",
                "intervention_type": "monitoring",
                "scale_tier": "standard",
                "cost_tl": 1_000_000.0,
                "protected_pinna": 40,
                "blue_carbon_tco2_yr": 40.0,
                "duration_months": 12,
                "requires_package_id": "",
            },
            {
                "package_id": "P-C",
                "region": "marmara_island",
                "station_id": "ST-11",
                "intervention_type": "seagrass_restoration",
                "scale_tier": "standard",
                "cost_tl": 1_000_000.0,
                "protected_pinna": 0,
                "blue_carbon_tco2_yr": 100.0,
                "duration_months": 24,
                "requires_package_id": "",
            },
        ]
    )

    pareto = compute_pareto_frontier(
        nonconvex,
        budget_tl=1_000_000.0,
        n_points=10,
        enforce_prerequisites=False,
    )
    coords = set(
        zip(
            pareto.points_df["protected_pinna"].astype(int),
            pareto.points_df["blue_carbon_tco2_yr"].round(1),
        )
    )
    assert coords == {(100, 0.0), (40, 40.0), (0, 100.0)}


def test_budget_impact_curve_monotonicity() -> None:
    """Composite impact score increases monotonically across an ascending budget grid."""
    ds = load_all_data(auto_generate=False)
    curve = compute_budget_impact_curve(
        ds.interventions,
        budgets_tl=[0.0, 2_000_000.0, 4_000_000.0, 8_000_000.0, 15_000_000.0],
        lambda_pinna=0.5,
        enforce_prerequisites=True,
    )

    assert len(curve) == 5
    assert curve["budget_tl"].is_monotonic_increasing
    assert curve["composite_score"].is_monotonic_increasing
    assert float(curve.iloc[0]["composite_score"]) == 0.0
    assert float(curve.iloc[-1]["composite_score"]) > 0.5
    assert (curve["total_cost_tl"] <= curve["budget_tl"] + 1e-6).all()


def test_invalid_inputs_raise_value_error() -> None:
    """Malformed budgets, lambdas, point counts, or empty tables raise ValueError."""
    ds = load_all_data(auto_generate=False)

    with pytest.raises(ValueError, match="empty"):
        solve_portfolio_weighted(ds.interventions.iloc[0:0])

    with pytest.raises(ValueError, match="budget_tl"):
        solve_portfolio_weighted(ds.interventions, budget_tl=-1.0)

    with pytest.raises(ValueError, match="lambda_pinna"):
        solve_portfolio_weighted(ds.interventions, lambda_pinna=1.2)

    with pytest.raises(ValueError, match="n_points"):
        compute_pareto_frontier(ds.interventions, n_points=1)

    with pytest.raises(ValueError, match="non-negative"):
        compute_budget_impact_curve(ds.interventions, budgets_tl=[-100_000.0, 1_000_000.0])
