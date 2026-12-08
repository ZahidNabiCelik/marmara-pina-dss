"""Module 2: Eco-Mooring Placement Optimization Engine (MCLP + Min-Spacing).

Solves a Maximal Covering Location Problem (MCLP) with pairwise minimum-spacing
conflict constraints (d_min) using PuLP/CBC to select optimal eco-mooring buoy
locations under budget (TL) and cardinality (K_max) limits.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import pandas as pd
import pulp

from src.config import SCIENTIFIC_CONSTANTS
from src.geo.spatial import build_conflict_pairs, build_coverage_map

DEFAULT_MOORING_BUDGET_TL: float = 3_000_000.0
DEFAULT_MOORING_K_MAX: int = 15
DEFAULT_COVERAGE_RADIUS_M: float = 250.0
DEFAULT_MIN_SPACING_M: float = 80.0

VALID_WEIGHT_MODES: tuple[str, ...] = (
    "risk_weighted_pinna",
    "pinna_count",
    "mcdm_priority",
)


@dataclass(frozen=True)
class EcoMooringKPIs:
    """Aggregated ecological and operational KPIs for an eco-mooring solution."""

    n_selected_buoys: int
    n_covered_stations: int
    total_stations: int
    station_coverage_pct: float
    total_cost_tl: float
    budget_utilization_pct: float
    total_boat_capacity: int
    protected_pinna_count: int
    total_pinna_count: int
    pinna_coverage_pct: float
    saved_filtration_m3_yr: float
    prevented_annual_pinna_loss: float
    prevented_loss_filtration_m3_yr: float
    protected_seagrass_area_m2: float
    protected_blue_carbon_tco2_yr: float
    n_conflict_pairs: int


@dataclass(frozen=True)
class EcoMooringResult:
    """Complete output bundle from the Module 2 MCLP solver."""

    status: str
    solve_time_s: float
    objective_value: float
    kpis: EcoMooringKPIs
    selected_candidates: pd.DataFrame
    station_coverage: pd.DataFrame
    conflict_pairs: list[tuple[str, str]]
    parameters: dict[str, Any]


def compute_station_demand_weights(
    stations_df: pd.DataFrame,
    weight_mode: str = "risk_weighted_pinna",
) -> dict[str, float]:
    """Compute per-station MCLP coverage demand weights for the chosen mode."""
    if stations_df.empty:
        raise ValueError("stations_df must not be empty.")
    if weight_mode not in VALID_WEIGHT_MODES:
        raise ValueError(
            f"Unknown weight_mode '{weight_mode}'. Must be one of {VALID_WEIGHT_MODES}."
        )

    if weight_mode == "mcdm_priority" and "priority_score" not in stations_df.columns:
        raise ValueError(
            "stations_df must contain 'priority_score' when weight_mode='mcdm_priority'."
        )

    weights: dict[str, float] = {}
    for _, row in stations_df.iterrows():
        sid = str(row["station_id"])
        if weight_mode == "risk_weighted_pinna":
            val = float(row["pinna_count"]) * float(row["anthropogenic_mortality_risk"])
        elif weight_mode == "pinna_count":
            val = float(row["pinna_count"])
        else:
            val = float(row["priority_score"])
        weights[sid] = max(0.0, val)
    return weights


def _validate_mclp_inputs(
    stations_df: pd.DataFrame,
    candidates_df: pd.DataFrame,
    budget_tl: float,
    k_max: int,
    coverage_radius_m: float,
    min_spacing_m: float,
    weight_mode: str,
    time_limit_s: float,
) -> None:
    """Validate MCLP model inputs and solver parameters."""
    if stations_df.empty:
        raise ValueError("stations_df must not be empty.")
    if candidates_df.empty:
        raise ValueError("candidates_df must not be empty.")
    if budget_tl < 0.0:
        raise ValueError(f"budget_tl must be non-negative, got {budget_tl}.")
    if k_max < 0:
        raise ValueError(f"k_max must be non-negative, got {k_max}.")
    if coverage_radius_m <= 0.0:
        raise ValueError(f"coverage_radius_m must be positive, got {coverage_radius_m}.")
    if min_spacing_m < 0.0:
        raise ValueError(f"min_spacing_m must be non-negative, got {min_spacing_m}.")
    if time_limit_s <= 0.0:
        raise ValueError(f"time_limit_s must be positive, got {time_limit_s}.")
    if weight_mode not in VALID_WEIGHT_MODES:
        raise ValueError(
            f"Unknown weight_mode '{weight_mode}'. Must be one of {VALID_WEIGHT_MODES}."
        )


def solve_eco_mooring_mclp(
    stations_df: pd.DataFrame,
    candidates_df: pd.DataFrame,
    budget_tl: float = DEFAULT_MOORING_BUDGET_TL,
    k_max: int = DEFAULT_MOORING_K_MAX,
    coverage_radius_m: float = DEFAULT_COVERAGE_RADIUS_M,
    min_spacing_m: float = DEFAULT_MIN_SPACING_M,
    weight_mode: str = "risk_weighted_pinna",
    time_limit_s: float = 30.0,
) -> EcoMooringResult:
    """Solve the Eco-Mooring MCLP with budget, cardinality, and d_min spacing constraints."""
    _validate_mclp_inputs(
        stations_df=stations_df,
        candidates_df=candidates_df,
        budget_tl=budget_tl,
        k_max=k_max,
        coverage_radius_m=coverage_radius_m,
        min_spacing_m=min_spacing_m,
        weight_mode=weight_mode,
        time_limit_s=time_limit_s,
    )

    demand_weights = compute_station_demand_weights(stations_df, weight_mode=weight_mode)
    coverage_map = build_coverage_map(
        demand_df=stations_df,
        candidate_df=candidates_df,
        radius_m=coverage_radius_m,
    )
    conflict_pairs = build_conflict_pairs(
        candidate_df=candidates_df,
        min_spacing_m=min_spacing_m,
    )

    station_ids = stations_df["station_id"].astype(str).tolist()
    candidate_ids = candidates_df["candidate_id"].astype(str).tolist()
    cost_by_candidate = {
        str(row["candidate_id"]): float(row["install_cost_tl"])
        for _, row in candidates_df.iterrows()
    }

    problem = pulp.LpProblem("EcoMooringMCLP", pulp.LpMaximize)
    x_vars = pulp.LpVariable.dicts("x", candidate_ids, cat=pulp.LpBinary)
    y_vars = pulp.LpVariable.dicts("y", station_ids, cat=pulp.LpBinary)

    for sid in station_ids:
        covering = coverage_map.get(sid, [])
        if covering:
            problem += (
                y_vars[sid] <= pulp.lpSum(x_vars[cid] for cid in covering),
                f"cover_{sid}",
            )
        else:
            problem += (y_vars[sid] == 0, f"uncoverable_{sid}")

    problem += (
        pulp.lpSum(cost_by_candidate[cid] * x_vars[cid] for cid in candidate_ids)
        <= float(budget_tl),
        "budget_limit",
    )
    problem += (
        pulp.lpSum(x_vars[cid] for cid in candidate_ids) <= int(k_max),
        "max_buoys_limit",
    )

    for idx, (cid_a, cid_b) in enumerate(conflict_pairs):
        problem += (
            x_vars[cid_a] + x_vars[cid_b] <= 1,
            f"spacing_conflict_{idx}",
        )

    pos_weights = [w for w in demand_weights.values() if w > 0.0]
    total_all_cost = max(1.0, float(candidates_df["install_cost_tl"].sum()))
    if pos_weights:
        min_pos_weight = min(pos_weights)
        cost_penalty = (1e-4 * min_pos_weight) / total_all_cost
    else:
        cost_penalty = 1e-6 / total_all_cost

    coverage_expr = pulp.lpSum(demand_weights[sid] * y_vars[sid] for sid in station_ids)
    cost_expr = pulp.lpSum(cost_by_candidate[cid] * x_vars[cid] for cid in candidate_ids)
    problem += coverage_expr - cost_penalty * cost_expr, "weighted_coverage_objective"

    solver = pulp.PULP_CBC_CMD(msg=False, timeLimit=float(time_limit_s), gapRel=0.0)
    t_start = time.perf_counter()
    problem.solve(solver)
    solve_time_s = time.perf_counter() - t_start
    status = pulp.LpStatus.get(problem.status, "Unknown")

    if status != "Optimal":
        raise RuntimeError(f"Eco-mooring MCLP solver did not reach Optimal status: {status}.")

    selected_id_set = {
        cid for cid in candidate_ids if (pulp.value(x_vars[cid]) or 0.0) > 0.5
    }
    covered_id_set = {
        sid for sid in station_ids if (pulp.value(y_vars[sid]) or 0.0) > 0.5
    }

    pure_objective = float(sum(demand_weights[sid] for sid in covered_id_set))

    # Build reverse mapping from selected candidate to covered stations within radius_m.
    covered_by_candidate: dict[str, list[str]] = {cid: [] for cid in selected_id_set}
    covering_for_station: dict[str, list[str]] = {}
    for sid in station_ids:
        active_covering = [cid for cid in coverage_map.get(sid, []) if cid in selected_id_set]
        covering_for_station[sid] = active_covering
        if sid in covered_id_set:
            for cid in active_covering:
                covered_by_candidate[cid].append(sid)

    selected_df = candidates_df.loc[
        candidates_df["candidate_id"].astype(str).isin(selected_id_set)
    ].copy()
    if selected_df.empty:
        selected_df["n_covered_stations"] = pd.Series(dtype=int)
        selected_df["covered_station_ids"] = pd.Series(dtype=object)
    else:
        selected_df["covered_station_ids"] = [
            covered_by_candidate[str(cid)] for cid in selected_df["candidate_id"]
        ]
        selected_df["n_covered_stations"] = [
            len(covered_by_candidate[str(cid)]) for cid in selected_df["candidate_id"]
        ]
        selected_df = selected_df.reset_index(drop=True)

    station_cov_df = stations_df.copy()
    station_cov_df["demand_weight"] = [
        round(demand_weights[str(sid)], 4) for sid in station_cov_df["station_id"]
    ]
    station_cov_df["is_covered"] = [
        str(sid) in covered_id_set for sid in station_cov_df["station_id"]
    ]
    station_cov_df["covering_candidate_ids"] = [
        covering_for_station[str(sid)] for sid in station_cov_df["station_id"]
    ]
    station_cov_df["prevented_annual_pinna_loss"] = [
        round(
            float(row["pinna_count"]) * float(row["anthropogenic_mortality_risk"])
            if str(row["station_id"]) in covered_id_set
            else 0.0,
            4,
        )
        for _, row in station_cov_df.iterrows()
    ]
    station_cov_df["saved_filtration_m3_yr"] = [
        round(
            float(row["pinna_count"]) * SCIENTIFIC_CONSTANTS.pinna_filtration_m3_per_year
            if str(row["station_id"]) in covered_id_set
            else 0.0,
            2,
        )
        for _, row in station_cov_df.iterrows()
    ]

    kpis = _compute_kpis(
        stations_df=stations_df,
        selected_df=selected_df,
        station_cov_df=station_cov_df,
        budget_tl=float(budget_tl),
        n_conflict_pairs=len(conflict_pairs),
    )

    return EcoMooringResult(
        status=status,
        solve_time_s=round(solve_time_s, 4),
        objective_value=round(pure_objective, 6),
        kpis=kpis,
        selected_candidates=selected_df,
        station_coverage=station_cov_df,
        conflict_pairs=conflict_pairs,
        parameters={
            "budget_tl": float(budget_tl),
            "k_max": int(k_max),
            "coverage_radius_m": float(coverage_radius_m),
            "min_spacing_m": float(min_spacing_m),
            "weight_mode": weight_mode,
        },
    )


def _compute_kpis(
    stations_df: pd.DataFrame,
    selected_df: pd.DataFrame,
    station_cov_df: pd.DataFrame,
    budget_tl: float,
    n_conflict_pairs: int,
) -> EcoMooringKPIs:
    """Compute aggregated ecological and financial KPIs for an MCLP solution."""
    covered_mask = station_cov_df["is_covered"]
    covered_stations = station_cov_df.loc[covered_mask]

    n_selected = int(len(selected_df))
    n_covered = int(covered_mask.sum())
    total_stations = int(len(stations_df))
    station_cov_pct = (100.0 * n_covered / total_stations) if total_stations > 0 else 0.0

    total_cost_tl = float(selected_df["install_cost_tl"].sum()) if n_selected > 0 else 0.0
    budget_util_pct = (100.0 * total_cost_tl / budget_tl) if budget_tl > 0.0 else 0.0
    total_boat_cap = int(selected_df["boat_capacity"].sum()) if n_selected > 0 else 0

    protected_pinna = int(covered_stations["pinna_count"].sum()) if n_covered > 0 else 0
    total_pinna = int(stations_df["pinna_count"].sum())
    pinna_cov_pct = (100.0 * protected_pinna / total_pinna) if total_pinna > 0 else 0.0

    filt_rate = SCIENTIFIC_CONSTANTS.pinna_filtration_m3_per_year
    saved_filtration = float(protected_pinna) * filt_rate
    prevented_loss = (
        float(
            (
                covered_stations["pinna_count"].astype(float)
                * covered_stations["anthropogenic_mortality_risk"].astype(float)
            ).sum()
        )
        if n_covered > 0
        else 0.0
    )
    prevented_loss_filt = prevented_loss * filt_rate

    protected_area = (
        float(covered_stations["seagrass_area_m2"].sum()) if n_covered > 0 else 0.0
    )
    protected_carbon = (
        float(covered_stations["blue_carbon_tco2_yr"].sum()) if n_covered > 0 else 0.0
    )

    return EcoMooringKPIs(
        n_selected_buoys=n_selected,
        n_covered_stations=n_covered,
        total_stations=total_stations,
        station_coverage_pct=round(station_cov_pct, 2),
        total_cost_tl=round(total_cost_tl, 2),
        budget_utilization_pct=round(budget_util_pct, 2),
        total_boat_capacity=total_boat_cap,
        protected_pinna_count=protected_pinna,
        total_pinna_count=total_pinna,
        pinna_coverage_pct=round(pinna_cov_pct, 2),
        saved_filtration_m3_yr=round(saved_filtration, 2),
        prevented_annual_pinna_loss=round(prevented_loss, 2),
        prevented_loss_filtration_m3_yr=round(prevented_loss_filt, 2),
        protected_seagrass_area_m2=round(protected_area, 1),
        protected_blue_carbon_tco2_yr=round(protected_carbon, 3),
        n_conflict_pairs=n_conflict_pairs,
    )
