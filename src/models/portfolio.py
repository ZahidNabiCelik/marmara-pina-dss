"""Module 3: Conservation & Restoration Portfolio Optimization Engine.

Solves a multi-objective 0-1 Knapsack optimization model in TL using PuLP/CBC:
1. Normalized weighted-sum mode (lambda_pinna in [0, 1]) balancing Pinna nobilis
   protection against blue carbon sequestration.
2. Exact 2-step lexicographic epsilon-constraint Pareto frontier generation
   (Pinna nobilis vs. Blue Carbon tCO2/yr) capable of finding unsupported
   non-convex interior portfolios.
3. Budget-vs-Ecological-Impact sensitivity curve under consistent reference bounds.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np
import pandas as pd
import pulp

from src.config import SCIENTIFIC_CONSTANTS

DEFAULT_PORTFOLIO_BUDGET_TL: float = 8_000_000.0
DEFAULT_LAMBDA_PINNA: float = 0.5
DEFAULT_PARETO_POINTS: int = 15


@dataclass(frozen=True)
class PortfolioResult:
    """Result of a single-portfolio 0-1 Knapsack optimization solve."""

    status: str
    solve_time_s: float
    budget_tl: float
    lambda_pinna: float
    enforce_prerequisites: bool
    enforce_region_type_exclusivity: bool
    selected_packages: pd.DataFrame
    selected_package_ids: list[str]
    total_cost_tl: float
    remaining_budget_tl: float
    budget_utilization_pct: float
    total_protected_pinna: int
    total_blue_carbon_tco2_yr: float
    saved_filtration_m3_yr: float
    normalized_pinna_score: float
    normalized_carbon_score: float
    composite_score: float
    n_packages: int
    n_regions_covered: int
    cost_by_type: dict[str, float]
    cost_by_region: dict[str, float]
    anchor_bounds: dict[str, float]


@dataclass(frozen=True)
class ParetoFrontierResult:
    """Non-dominated Pareto frontier generated via epsilon-constraint optimization."""

    budget_tl: float
    enforce_prerequisites: bool
    enforce_region_type_exclusivity: bool
    solve_time_s: float
    points_df: pd.DataFrame
    portfolios: list[PortfolioResult]
    anchor_bounds: dict[str, float]


def is_pareto_nondominated(
    points: Sequence[tuple[float, float]],
    tol: float = 1e-6,
) -> bool:
    """Return True if no point dominates any other point under maximization."""
    pts = list(points)
    for i, (p_i, c_i) in enumerate(pts):
        for j, (p_j, c_j) in enumerate(pts):
            if i == j:
                continue
            if p_j >= p_i - tol and c_j >= c_i - tol and (
                p_j > p_i + tol or c_j > c_i + tol
            ):
                return False
    return True


def _prepare_interventions_df(interventions_df: pd.DataFrame) -> pd.DataFrame:
    """Validate non-empty interventions table and normalize prerequisite strings."""
    if interventions_df.empty:
        raise ValueError("interventions_df must not be empty.")
    df = interventions_df.copy()
    if "requires_package_id" in df.columns:
        df.loc[:, "requires_package_id"] = (
            df["requires_package_id"].fillna("").astype(str).str.strip()
        )
    else:
        df.loc[:, "requires_package_id"] = ""
    if not df["package_id"].astype(str).is_unique:
        raise ValueError("interventions_df.package_id must be unique.")
    return df


def _build_base_portfolio_model(
    df: pd.DataFrame,
    budget_tl: float,
    enforce_prerequisites: bool,
    enforce_region_type_exclusivity: bool,
    problem_name: str = "ConservationPortfolio",
) -> tuple[
    pulp.LpProblem,
    dict[str, pulp.LpVariable],
    pulp.LpAffineExpression,
    pulp.LpAffineExpression,
    pulp.LpAffineExpression,
]:
    """Construct the base PuLP 0-1 Knapsack model with budget and structural constraints."""
    pkg_ids = df["package_id"].astype(str).tolist()
    cost_map = {str(r["package_id"]): float(r["cost_tl"]) for _, r in df.iterrows()}
    pinna_map = {
        str(r["package_id"]): float(r["protected_pinna"]) for _, r in df.iterrows()
    }
    carbon_map = {
        str(r["package_id"]): float(r["blue_carbon_tco2_yr"]) for _, r in df.iterrows()
    }

    problem = pulp.LpProblem(problem_name, pulp.LpMaximize)
    z_vars = pulp.LpVariable.dicts("z", pkg_ids, cat=pulp.LpBinary)

    cost_expr = pulp.lpSum(cost_map[pid] * z_vars[pid] for pid in pkg_ids)
    pinna_expr = pulp.lpSum(pinna_map[pid] * z_vars[pid] for pid in pkg_ids)
    carbon_expr = pulp.lpSum(carbon_map[pid] * z_vars[pid] for pid in pkg_ids)

    problem += (cost_expr <= float(budget_tl), "budget_limit")

    if enforce_region_type_exclusivity:
        grouped = df.groupby(["region", "intervention_type"], sort=False)
        for idx, (_, group) in enumerate(grouped):
            group_ids = group["package_id"].astype(str).tolist()
            if len(group_ids) > 1:
                problem += (
                    pulp.lpSum(z_vars[pid] for pid in group_ids) <= 1,
                    f"region_type_excl_{idx}",
                )

    if enforce_prerequisites:
        for _, row in df.iterrows():
            pid = str(row["package_id"])
            req_id = str(row["requires_package_id"]).strip()
            if req_id:
                if req_id in z_vars:
                    problem += (
                        z_vars[pid] <= z_vars[req_id],
                        f"prereq_{pid}_requires_{req_id}",
                    )
                else:
                    problem += (z_vars[pid] == 0, f"missing_prereq_{pid}")

    return problem, z_vars, pinna_expr, carbon_expr, cost_expr


def _solve_problem(
    problem: pulp.LpProblem,
    z_vars: dict[str, pulp.LpVariable],
    df: pd.DataFrame,
    time_limit_s: float,
) -> tuple[str, list[str], float, float]:
    """Solve a PuLP portfolio problem and return status, selected IDs, Pinna, Carbon."""
    solver = pulp.PULP_CBC_CMD(msg=False, timeLimit=float(time_limit_s), gapRel=0.0)
    problem.solve(solver)
    status = pulp.LpStatus.get(problem.status, "Unknown")
    if status != "Optimal":
        return status, [], 0.0, 0.0

    selected_ids = [
        str(pid)
        for pid in df["package_id"].astype(str)
        if (pulp.value(z_vars[str(pid)]) or 0.0) > 0.5
    ]
    sel_df = df.loc[df["package_id"].astype(str).isin(selected_ids)]
    total_pinna = float(sel_df["protected_pinna"].sum()) if not sel_df.empty else 0.0
    total_carbon = (
        float(sel_df["blue_carbon_tco2_yr"].sum()) if not sel_df.empty else 0.0
    )
    return status, selected_ids, total_pinna, total_carbon


def _solve_lexicographic_anchor(
    df: pd.DataFrame,
    budget_tl: float,
    primary: str,
    enforce_prerequisites: bool,
    enforce_region_type_exclusivity: bool,
    time_limit_s: float,
) -> tuple[list[str], float, float]:
    """Solve a 2-step lexicographic anchor ('pinna' first or 'carbon' first)."""
    total_cost_all = max(1.0, float(df["cost_tl"].sum()))

    # Step 1: Maximize primary objective.
    prob1, z1, p_expr1, c_expr1, _ = _build_base_portfolio_model(
        df=df,
        budget_tl=budget_tl,
        enforce_prerequisites=enforce_prerequisites,
        enforce_region_type_exclusivity=enforce_region_type_exclusivity,
        problem_name=f"Anchor_{primary}_step1",
    )
    prob1 += (p_expr1 if primary == "pinna" else c_expr1, "primary_obj")
    status1, _, p1, c1 = _solve_problem(prob1, z1, df, time_limit_s=time_limit_s)
    if status1 != "Optimal":
        raise RuntimeError(f"Anchor step 1 ({primary}) failed with status: {status1}.")

    # Step 2: Maximize secondary objective while preserving primary optimum, breaking ties by min cost.
    prob2, z2, p_expr2, c_expr2, cost_expr2 = _build_base_portfolio_model(
        df=df,
        budget_tl=budget_tl,
        enforce_prerequisites=enforce_prerequisites,
        enforce_region_type_exclusivity=enforce_region_type_exclusivity,
        problem_name=f"Anchor_{primary}_step2",
    )
    if primary == "pinna":
        prob2 += (p_expr2 >= p1 - 1e-6, "fix_pinna_opt")
        prob2 += (c_expr2 - 1e-6 * (cost_expr2 / total_cost_all), "secondary_carbon")
    else:
        prob2 += (c_expr2 >= c1 - 1e-6, "fix_carbon_opt")
        prob2 += (p_expr2 - 1e-6 * (cost_expr2 / total_cost_all), "secondary_pinna")

    status2, sel2, p2, c2 = _solve_problem(prob2, z2, df, time_limit_s=time_limit_s)
    if status2 != "Optimal":
        raise RuntimeError(f"Anchor step 2 ({primary}) failed with status: {status2}.")
    return sel2, p2, c2


def _compute_anchor_bounds(
    df: pd.DataFrame,
    budget_tl: float,
    enforce_prerequisites: bool,
    enforce_region_type_exclusivity: bool,
    time_limit_s: float,
) -> tuple[dict[str, float], tuple[list[str], float, float], tuple[list[str], float, float]]:
    """Compute both lexicographic Pareto endpoints and return normalized bounds dict."""
    pinna_anchor = _solve_lexicographic_anchor(
        df=df,
        budget_tl=budget_tl,
        primary="pinna",
        enforce_prerequisites=enforce_prerequisites,
        enforce_region_type_exclusivity=enforce_region_type_exclusivity,
        time_limit_s=time_limit_s,
    )
    carbon_anchor = _solve_lexicographic_anchor(
        df=df,
        budget_tl=budget_tl,
        primary="carbon",
        enforce_prerequisites=enforce_prerequisites,
        enforce_region_type_exclusivity=enforce_region_type_exclusivity,
        time_limit_s=time_limit_s,
    )
    bounds = {
        "pinna_min": float(carbon_anchor[1]),
        "pinna_max": float(pinna_anchor[1]),
        "carbon_min": float(pinna_anchor[2]),
        "carbon_max": float(carbon_anchor[2]),
    }
    return bounds, pinna_anchor, carbon_anchor


def _assemble_portfolio_result(
    df: pd.DataFrame,
    selected_ids: list[str],
    status: str,
    solve_time_s: float,
    budget_tl: float,
    lambda_pinna: float,
    enforce_prerequisites: bool,
    enforce_region_type_exclusivity: bool,
    anchor_bounds: Mapping[str, float],
) -> PortfolioResult:
    """Build a PortfolioResult dataclass from selected package IDs."""
    selected_set = set(selected_ids)
    selected_df = df.loc[df["package_id"].astype(str).isin(selected_set)].copy()
    selected_df = selected_df.reset_index(drop=True)

    total_cost = float(selected_df["cost_tl"].sum()) if not selected_df.empty else 0.0
    remaining_budget = max(0.0, float(budget_tl) - total_cost)
    budget_util = (100.0 * total_cost / budget_tl) if budget_tl > 0.0 else 0.0
    total_pinna = int(round(float(selected_df["protected_pinna"].sum()))) if not selected_df.empty else 0
    total_carbon = (
        float(selected_df["blue_carbon_tco2_yr"].sum()) if not selected_df.empty else 0.0
    )
    saved_filtration = float(total_pinna) * SCIENTIFIC_CONSTANTS.pinna_filtration_m3_per_year

    p_min = float(anchor_bounds["pinna_min"])
    p_max = float(anchor_bounds["pinna_max"])
    c_min = float(anchor_bounds["carbon_min"])
    c_max = float(anchor_bounds["carbon_max"])

    if p_max - p_min > 1e-9:
        norm_p = (float(total_pinna) - p_min) / (p_max - p_min)
    elif p_max > 0.0:
        norm_p = float(total_pinna) / p_max
    else:
        norm_p = 0.0

    if c_max - c_min > 1e-9:
        norm_c = (total_carbon - c_min) / (c_max - c_min)
    elif c_max > 0.0:
        norm_c = total_carbon / c_max
    else:
        norm_c = 0.0

    norm_p = float(np.clip(norm_p, 0.0, 1.0))
    norm_c = float(np.clip(norm_c, 0.0, 1.0))
    composite = float(lambda_pinna) * norm_p + (1.0 - float(lambda_pinna)) * norm_c

    cost_by_type = (
        {
            str(k): round(float(v), 2)
            for k, v in selected_df.groupby("intervention_type")["cost_tl"].sum().items()
        }
        if not selected_df.empty
        else {}
    )
    cost_by_region = (
        {
            str(k): round(float(v), 2)
            for k, v in selected_df.groupby("region")["cost_tl"].sum().items()
        }
        if not selected_df.empty
        else {}
    )

    return PortfolioResult(
        status=status,
        solve_time_s=round(solve_time_s, 4),
        budget_tl=float(budget_tl),
        lambda_pinna=float(lambda_pinna),
        enforce_prerequisites=bool(enforce_prerequisites),
        enforce_region_type_exclusivity=bool(enforce_region_type_exclusivity),
        selected_packages=selected_df,
        selected_package_ids=selected_df["package_id"].astype(str).tolist(),
        total_cost_tl=round(total_cost, 2),
        remaining_budget_tl=round(remaining_budget, 2),
        budget_utilization_pct=round(budget_util, 2),
        total_protected_pinna=total_pinna,
        total_blue_carbon_tco2_yr=round(total_carbon, 3),
        saved_filtration_m3_yr=round(saved_filtration, 2),
        normalized_pinna_score=round(norm_p, 4),
        normalized_carbon_score=round(norm_c, 4),
        composite_score=round(composite, 4),
        n_packages=int(len(selected_df)),
        n_regions_covered=int(selected_df["region"].nunique()) if not selected_df.empty else 0,
        cost_by_type=cost_by_type,
        cost_by_region=cost_by_region,
        anchor_bounds={k: round(float(v), 4) for k, v in anchor_bounds.items()},
    )


def solve_portfolio_weighted(
    interventions_df: pd.DataFrame,
    budget_tl: float = DEFAULT_PORTFOLIO_BUDGET_TL,
    lambda_pinna: float = DEFAULT_LAMBDA_PINNA,
    enforce_prerequisites: bool = True,
    enforce_region_type_exclusivity: bool = True,
    reference_bounds: Mapping[str, float] | None = None,
    time_limit_s: float = 30.0,
) -> PortfolioResult:
    """Solve the normalized weighted-sum 0-1 Knapsack portfolio optimization model."""
    df = _prepare_interventions_df(interventions_df)
    if budget_tl < 0.0:
        raise ValueError(f"budget_tl must be non-negative, got {budget_tl}.")
    if not 0.0 <= lambda_pinna <= 1.0:
        raise ValueError(f"lambda_pinna must lie in [0, 1], got {lambda_pinna}.")
    if time_limit_s <= 0.0:
        raise ValueError(f"time_limit_s must be positive, got {time_limit_s}.")

    t_start = time.perf_counter()

    if reference_bounds is None:
        anchor_bounds, pinna_anchor, carbon_anchor = _compute_anchor_bounds(
            df=df,
            budget_tl=float(budget_tl),
            enforce_prerequisites=enforce_prerequisites,
            enforce_region_type_exclusivity=enforce_region_type_exclusivity,
            time_limit_s=time_limit_s,
        )
        if lambda_pinna == 1.0:
            solve_time_s = time.perf_counter() - t_start
            return _assemble_portfolio_result(
                df=df,
                selected_ids=pinna_anchor[0],
                status="Optimal",
                solve_time_s=solve_time_s,
                budget_tl=budget_tl,
                lambda_pinna=lambda_pinna,
                enforce_prerequisites=enforce_prerequisites,
                enforce_region_type_exclusivity=enforce_region_type_exclusivity,
                anchor_bounds=anchor_bounds,
            )
        if lambda_pinna == 0.0:
            solve_time_s = time.perf_counter() - t_start
            return _assemble_portfolio_result(
                df=df,
                selected_ids=carbon_anchor[0],
                status="Optimal",
                solve_time_s=solve_time_s,
                budget_tl=budget_tl,
                lambda_pinna=lambda_pinna,
                enforce_prerequisites=enforce_prerequisites,
                enforce_region_type_exclusivity=enforce_region_type_exclusivity,
                anchor_bounds=anchor_bounds,
            )
    else:
        anchor_bounds = {k: float(v) for k, v in reference_bounds.items()}

    p_min = float(anchor_bounds["pinna_min"])
    p_max = float(anchor_bounds["pinna_max"])
    c_min = float(anchor_bounds["carbon_min"])
    c_max = float(anchor_bounds["carbon_max"])

    prob, z_vars, p_expr, c_expr, cost_expr = _build_base_portfolio_model(
        df=df,
        budget_tl=float(budget_tl),
        enforce_prerequisites=enforce_prerequisites,
        enforce_region_type_exclusivity=enforce_region_type_exclusivity,
        problem_name="WeightedPortfolio",
    )

    p_span = p_max - p_min
    c_span = c_max - c_min
    norm_p_expr = (p_expr - p_min) / p_span if p_span > 1e-9 else (p_expr / max(1.0, p_max))
    norm_c_expr = (c_expr - c_min) / c_span if c_span > 1e-9 else (c_expr / max(1.0, c_max))

    total_all_cost = max(1.0, float(df["cost_tl"].sum()))
    obj_expr = (
        float(lambda_pinna) * norm_p_expr
        + (1.0 - float(lambda_pinna)) * norm_c_expr
        - 1e-6 * (cost_expr / total_all_cost)
    )
    prob += obj_expr, "weighted_normalized_objective"

    status, selected_ids, _, _ = _solve_problem(prob, z_vars, df, time_limit_s=time_limit_s)
    solve_time_s = time.perf_counter() - t_start
    if status != "Optimal":
        raise RuntimeError(f"Weighted portfolio solver did not reach Optimal status: {status}.")

    return _assemble_portfolio_result(
        df=df,
        selected_ids=selected_ids,
        status=status,
        solve_time_s=solve_time_s,
        budget_tl=budget_tl,
        lambda_pinna=lambda_pinna,
        enforce_prerequisites=enforce_prerequisites,
        enforce_region_type_exclusivity=enforce_region_type_exclusivity,
        anchor_bounds=anchor_bounds,
    )


def _solve_epsilon_step(
    df: pd.DataFrame,
    budget_tl: float,
    epsilon_carbon: float,
    enforce_prerequisites: bool,
    enforce_region_type_exclusivity: bool,
    time_limit_s: float,
) -> tuple[list[str], float, float] | None:
    """Solve one 2-step lexicographic epsilon-constraint subproblem (Carbon >= epsilon)."""
    total_all_cost = max(1.0, float(df["cost_tl"].sum()))

    prob1, z1, p_expr1, c_expr1, _ = _build_base_portfolio_model(
        df=df,
        budget_tl=budget_tl,
        enforce_prerequisites=enforce_prerequisites,
        enforce_region_type_exclusivity=enforce_region_type_exclusivity,
        problem_name="ParetoEpsStep1",
    )
    prob1 += (c_expr1 >= float(epsilon_carbon), "epsilon_carbon_floor")
    prob1 += p_expr1, "max_pinna"

    status1, _, p1, _ = _solve_problem(prob1, z1, df, time_limit_s=time_limit_s)
    if status1 != "Optimal":
        return None

    prob2, z2, p_expr2, c_expr2, cost_expr2 = _build_base_portfolio_model(
        df=df,
        budget_tl=budget_tl,
        enforce_prerequisites=enforce_prerequisites,
        enforce_region_type_exclusivity=enforce_region_type_exclusivity,
        problem_name="ParetoEpsStep2",
    )
    prob2 += (c_expr2 >= float(epsilon_carbon), "epsilon_carbon_floor")
    prob2 += (p_expr2 >= p1 - 1e-6, "lock_optimal_pinna")
    prob2 += (c_expr2 - 1e-6 * (cost_expr2 / total_all_cost), "polish_carbon")

    status2, sel2, p2, c2 = _solve_problem(prob2, z2, df, time_limit_s=time_limit_s)
    if status2 != "Optimal":
        return None
    return sel2, p2, c2


def _filter_nondominated(
    candidates: Sequence[tuple[list[str], float, float, float]],
    tol: float = 1e-6,
) -> list[tuple[list[str], float, float, float]]:
    """Deduplicate and retain strictly non-dominated (ids, pinna, carbon, eps) records."""
    unique: dict[tuple[int, float], tuple[list[str], float, float, float]] = {}
    for sel_ids, pinna, carbon, eps in candidates:
        key = (int(round(pinna)), round(float(carbon), 4))
        if key not in unique:
            unique[key] = (sel_ids, float(pinna), float(carbon), float(eps))

    ordered = sorted(unique.values(), key=lambda item: (-item[1], -item[2]))
    nondominated: list[tuple[list[str], float, float, float]] = []
    max_carbon_seen = -float("inf")
    for item in ordered:
        _, _, carbon, _ = item
        if carbon > max_carbon_seen + tol:
            nondominated.append(item)
            max_carbon_seen = carbon
    return nondominated


def compute_pareto_frontier(
    interventions_df: pd.DataFrame,
    budget_tl: float = DEFAULT_PORTFOLIO_BUDGET_TL,
    n_points: int = DEFAULT_PARETO_POINTS,
    enforce_prerequisites: bool = True,
    enforce_region_type_exclusivity: bool = True,
    exact: bool = False,
    max_exact_points: int = 60,
    time_limit_s: float = 30.0,
) -> ParetoFrontierResult:
    """Generate the non-dominated Pareto frontier (Pinna vs. Blue Carbon) via epsilon-constraint."""
    df = _prepare_interventions_df(interventions_df)
    if budget_tl < 0.0:
        raise ValueError(f"budget_tl must be non-negative, got {budget_tl}.")
    if n_points < 2:
        raise ValueError(f"n_points must be at least 2, got {n_points}.")
    if max_exact_points < 2:
        raise ValueError(f"max_exact_points must be at least 2, got {max_exact_points}.")
    if time_limit_s <= 0.0:
        raise ValueError(f"time_limit_s must be positive, got {time_limit_s}.")

    t_start = time.perf_counter()
    anchor_bounds, pinna_anchor, carbon_anchor = _compute_anchor_bounds(
        df=df,
        budget_tl=float(budget_tl),
        enforce_prerequisites=enforce_prerequisites,
        enforce_region_type_exclusivity=enforce_region_type_exclusivity,
        time_limit_s=time_limit_s,
    )

    p_max = float(pinna_anchor[1])
    c_min_eff = float(pinna_anchor[2])
    p_min_eff = float(carbon_anchor[1])
    c_max = float(carbon_anchor[2])

    raw_points: list[tuple[list[str], float, float, float]] = [
        (pinna_anchor[0], p_max, c_min_eff, c_min_eff)
    ]

    if not (abs(p_max - p_min_eff) <= 1e-6 and abs(c_max - c_min_eff) <= 1e-6):
        if exact:
            current_c = c_min_eff
            for _ in range(max_exact_points - 1):
                eps = current_c + 1e-3
                if eps > c_max + 1e-6:
                    break
                step = _solve_epsilon_step(
                    df=df,
                    budget_tl=float(budget_tl),
                    epsilon_carbon=eps,
                    enforce_prerequisites=enforce_prerequisites,
                    enforce_region_type_exclusivity=enforce_region_type_exclusivity,
                    time_limit_s=time_limit_s,
                )
                if step is None:
                    break
                sel_ids, p_val, c_val = step
                raw_points.append((sel_ids, p_val, c_val, eps))
                if c_val <= current_c + 1e-6:
                    break
                current_c = c_val
        else:
            eps_grid = np.linspace(c_min_eff, c_max, int(n_points))
            current_c = c_min_eff
            for eps_val in eps_grid[1:]:
                eps = float(eps_val)
                if eps <= current_c + 1e-6:
                    continue
                step = _solve_epsilon_step(
                    df=df,
                    budget_tl=float(budget_tl),
                    epsilon_carbon=eps,
                    enforce_prerequisites=enforce_prerequisites,
                    enforce_region_type_exclusivity=enforce_region_type_exclusivity,
                    time_limit_s=time_limit_s,
                )
                if step is None:
                    continue
                sel_ids, p_val, c_val = step
                raw_points.append((sel_ids, p_val, c_val, eps))
                current_c = max(current_c, c_val)

            if current_c < c_max - 1e-6:
                raw_points.append((carbon_anchor[0], p_min_eff, c_max, c_max))

    nondominated = _filter_nondominated(raw_points)
    if not is_pareto_nondominated([(p, c) for _, p, c, _ in nondominated]):
        raise RuntimeError("Filtered Pareto frontier failed non-dominance verification.")

    solve_time_s = time.perf_counter() - t_start

    portfolios: list[PortfolioResult] = []
    point_rows: list[dict[str, object]] = []
    for idx, (sel_ids, _, _, eps_bound) in enumerate(nondominated, start=1):
        res = _assemble_portfolio_result(
            df=df,
            selected_ids=sel_ids,
            status="Optimal",
            solve_time_s=0.0,
            budget_tl=float(budget_tl),
            lambda_pinna=0.5,
            enforce_prerequisites=enforce_prerequisites,
            enforce_region_type_exclusivity=enforce_region_type_exclusivity,
            anchor_bounds=anchor_bounds,
        )
        portfolios.append(res)
        point_rows.append(
            {
                "point_id": idx,
                "protected_pinna": res.total_protected_pinna,
                "blue_carbon_tco2_yr": res.total_blue_carbon_tco2_yr,
                "saved_filtration_m3_yr": res.saved_filtration_m3_yr,
                "total_cost_tl": res.total_cost_tl,
                "budget_utilization_pct": res.budget_utilization_pct,
                "n_packages": res.n_packages,
                "n_regions_covered": res.n_regions_covered,
                "selected_package_ids": res.selected_package_ids,
                "epsilon_carbon_bound": round(float(eps_bound), 3),
            }
        )

    points_df = pd.DataFrame(point_rows)
    return ParetoFrontierResult(
        budget_tl=float(budget_tl),
        enforce_prerequisites=bool(enforce_prerequisites),
        enforce_region_type_exclusivity=bool(enforce_region_type_exclusivity),
        solve_time_s=round(solve_time_s, 4),
        points_df=points_df,
        portfolios=portfolios,
        anchor_bounds={k: round(float(v), 4) for k, v in anchor_bounds.items()},
    )


def compute_budget_impact_curve(
    interventions_df: pd.DataFrame,
    budgets_tl: Sequence[float] | None = None,
    lambda_pinna: float = DEFAULT_LAMBDA_PINNA,
    enforce_prerequisites: bool = True,
    enforce_region_type_exclusivity: bool = True,
    n_steps: int = 10,
    time_limit_s: float = 30.0,
) -> pd.DataFrame:
    """Evaluate optimal portfolio ecological impact across an ascending budget grid."""
    df = _prepare_interventions_df(interventions_df)
    if not 0.0 <= lambda_pinna <= 1.0:
        raise ValueError(f"lambda_pinna must lie in [0, 1], got {lambda_pinna}.")
    if n_steps < 2:
        raise ValueError(f"n_steps must be at least 2, got {n_steps}.")

    if budgets_tl is None:
        if enforce_region_type_exclusivity:
            max_feasible_cost = float(
                df.groupby(["region", "intervention_type"], sort=False)["cost_tl"].max().sum()
            )
        else:
            max_feasible_cost = float(df["cost_tl"].sum())
        budget_grid = sorted(
            {round(float(b), -3) for b in np.linspace(0.0, max_feasible_cost, int(n_steps))}
        )
        if 0.0 not in budget_grid:
            budget_grid = [0.0, *budget_grid]
    else:
        if len(budgets_tl) == 0:
            raise ValueError("budgets_tl must not be empty when provided.")
        for b in budgets_tl:
            if float(b) < 0.0:
                raise ValueError(f"All budgets must be non-negative, got {b}.")
        budget_grid = sorted({float(b) for b in budgets_tl})

    max_budget = max(budget_grid)
    max_bounds, _, _ = _compute_anchor_bounds(
        df=df,
        budget_tl=max_budget,
        enforce_prerequisites=enforce_prerequisites,
        enforce_region_type_exclusivity=enforce_region_type_exclusivity,
        time_limit_s=time_limit_s,
    )
    global_ref_bounds = {
        "pinna_min": 0.0,
        "pinna_max": float(max_bounds["pinna_max"]),
        "carbon_min": 0.0,
        "carbon_max": float(max_bounds["carbon_max"]),
    }

    rows: list[dict[str, object]] = []
    prev_budget: float | None = None
    prev_score: float | None = None
    for b_val in budget_grid:
        res = solve_portfolio_weighted(
            interventions_df=df,
            budget_tl=b_val,
            lambda_pinna=lambda_pinna,
            enforce_prerequisites=enforce_prerequisites,
            enforce_region_type_exclusivity=enforce_region_type_exclusivity,
            reference_bounds=global_ref_bounds,
            time_limit_s=time_limit_s,
        )
        if prev_budget is not None and prev_score is not None and b_val > prev_budget:
            delta_m_tl = (b_val - prev_budget) / 1_000_000.0
            marginal = (res.composite_score - prev_score) / delta_m_tl if delta_m_tl > 0.0 else 0.0
        else:
            marginal = 0.0

        rows.append(
            {
                "budget_tl": float(b_val),
                "total_cost_tl": res.total_cost_tl,
                "budget_utilization_pct": res.budget_utilization_pct,
                "n_packages": res.n_packages,
                "n_regions_covered": res.n_regions_covered,
                "protected_pinna": res.total_protected_pinna,
                "blue_carbon_tco2_yr": res.total_blue_carbon_tco2_yr,
                "saved_filtration_m3_yr": res.saved_filtration_m3_yr,
                "composite_score": res.composite_score,
                "marginal_score_per_million_tl": round(float(marginal), 4),
            }
        )
        prev_budget = b_val
        prev_score = res.composite_score

    return pd.DataFrame(rows)
