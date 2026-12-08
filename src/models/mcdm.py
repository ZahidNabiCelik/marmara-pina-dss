"""Module 1: Conservation Priority Decision Support Engine (AHP + TOPSIS).

Scores Sea of Marmara coastal stations across four domain criteria:
1. Seagrass area & habitat continuity (habitat_area_continuity)
2. Juvenile Pinna nobilis ratio / age structure (juvenile_ratio)
3. Blue carbon sequestration capacity (blue_carbon)
4. Anthropogenic & anchoring pressure (anchoring_pressure)

Maps stations into four TURMEPA-MCBU conservation classes using a transparent
two-axis Ecological Value x Human Pressure framework and provides weight
sensitivity analysis.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np
import pandas as pd

CRITERIA_ORDER: tuple[str, ...] = (
    "habitat_area_continuity",
    "juvenile_ratio",
    "blue_carbon",
    "anchoring_pressure",
)

ECOLOGICAL_CRITERIA: tuple[str, ...] = (
    "habitat_area_continuity",
    "juvenile_ratio",
    "blue_carbon",
)

CONSERVATION_CLASSES: tuple[str, ...] = (
    "critical_intervention",
    "absolute_protection",
    "high_protection",
    "restoration_priority",
)

SAATY_RI: dict[int, float] = {
    1: 0.0,
    2: 0.0,
    3: 0.58,
    4: 0.90,
    5: 1.12,
    6: 1.24,
    7: 1.32,
    8: 1.41,
    9: 1.45,
    10: 1.49,
}

AHP_PRESETS: dict[str, list[list[float]]] = {
    "balanced": [
        [1.0, 2.0, 2.0, 1.0],
        [0.5, 1.0, 1.0, 1.0],
        [0.5, 1.0, 1.0, 0.5],
        [1.0, 1.0, 2.0, 1.0],
    ],
    "ecological_refuge": [
        [1.0, 2.0, 2.0, 3.0],
        [0.5, 1.0, 2.0, 2.0],
        [0.5, 0.5, 1.0, 2.0],
        [1.0 / 3.0, 0.5, 0.5, 1.0],
    ],
    "urgent_threat": [
        [1.0, 2.0, 2.0, 0.5],
        [0.5, 1.0, 1.0, 1.0 / 3.0],
        [0.5, 1.0, 1.0, 1.0 / 3.0],
        [2.0, 3.0, 3.0, 1.0],
    ],
    "blue_carbon_focus": [
        [1.0, 2.0, 0.5, 2.0],
        [0.5, 1.0, 1.0 / 3.0, 1.0],
        [2.0, 3.0, 1.0, 3.0],
        [0.5, 1.0, 1.0 / 3.0, 1.0],
    ],
}


@dataclass(frozen=True)
class AHPResult:
    """Result of Analytic Hierarchy Process (AHP) pairwise weighting."""

    weights: dict[str, float]
    lambda_max: float
    ci: float
    cr: float
    is_consistent: bool


@dataclass(frozen=True)
class MCDMResult:
    """Complete MCDM scoring, ranking, and 4-class assignment output."""

    scored_stations: pd.DataFrame
    weights: dict[str, float]
    ecological_weights: dict[str, float]
    thresholds: dict[str, float]
    ahp_result: AHPResult | None = None


def normalize_weights(
    weights: Mapping[str, float],
    criteria: Sequence[str] = CRITERIA_ORDER,
) -> dict[str, float]:
    """Validate non-negative criterion weights and normalize them to sum to 1.0."""
    missing = [c for c in criteria if c not in weights]
    if missing:
        raise ValueError(f"Missing criterion weights: {missing}")

    values: list[float] = []
    for c in criteria:
        val = float(weights[c])
        if not np.isfinite(val) or val < 0.0:
            raise ValueError(f"Weight for '{c}' must be finite and non-negative, got {val}.")
        values.append(val)

    total = float(sum(values))
    if total <= 0.0:
        raise ValueError("At least one criterion weight must be strictly positive.")

    return {c: float(v / total) for c, v in zip(criteria, values)}


def compute_ahp_weights(
    pairwise_matrix: np.ndarray | Sequence[Sequence[float]],
    criteria: Sequence[str] = CRITERIA_ORDER,
) -> AHPResult:
    """Compute AHP priority weights via principal eigenvector and check Consistency Ratio (CR)."""
    mat = np.asarray(pairwise_matrix, dtype=float)
    n = len(criteria)
    if mat.shape != (n, n):
        raise ValueError(f"Pairwise matrix must have shape ({n}, {n}), got {mat.shape}.")
    if not np.all(np.isfinite(mat)) or np.any(mat <= 0.0):
        raise ValueError("All pairwise comparison entries must be finite and strictly positive.")
    if not np.allclose(np.diag(mat), 1.0, atol=1e-6):
        raise ValueError("Diagonal entries of an AHP pairwise matrix must equal 1.0.")

    reciprocity_errors = np.abs(mat * mat.T - 1.0)
    if np.any(reciprocity_errors >= 1e-2):
        raise ValueError("AHP pairwise matrix must satisfy reciprocity (a_ij * a_ji == 1).")

    eigenvalues, eigenvectors = np.linalg.eig(mat)
    max_idx = int(np.argmax(np.real(eigenvalues)))
    lambda_max = float(np.real(eigenvalues[max_idx]))
    principal_vec = np.real(eigenvectors[:, max_idx])
    if float(np.sum(principal_vec)) < 0.0:
        principal_vec = -principal_vec
    principal_vec = np.maximum(principal_vec, 0.0)
    vec_sum = float(np.sum(principal_vec))
    if vec_sum <= 0.0:
        raise ValueError("Failed to extract positive principal eigenvector from AHP matrix.")

    norm_vec = principal_vec / vec_sum
    weights = {c: float(w) for c, w in zip(criteria, norm_vec)}

    ci = max(0.0, (lambda_max - n) / (n - 1)) if n > 1 else 0.0
    ri = SAATY_RI.get(n, 1.49)
    cr = ci / ri if ri > 0.0 else 0.0
    is_consistent = bool(cr < 0.10)

    return AHPResult(
        weights=weights,
        lambda_max=lambda_max,
        ci=ci,
        cr=cr,
        is_consistent=is_consistent,
    )


def compute_habitat_area_continuity_score(df: pd.DataFrame) -> pd.Series:
    """Combine log-scaled seagrass area (0-100) and habitat continuity index equally."""
    areas = df["seagrass_area_m2"].to_numpy(dtype=float)
    continuity = df["habitat_continuity_idx"].to_numpy(dtype=float)
    log_area = np.log1p(np.maximum(areas, 0.0))
    max_log = float(np.max(log_area)) if log_area.size > 0 else 0.0
    area_norm = (log_area / max_log) * 100.0 if max_log > 0.0 else np.zeros_like(log_area)
    return pd.Series(0.5 * area_norm + 0.5 * continuity, index=df.index, dtype=float)


def compute_topsis_scores(
    decision_matrix: np.ndarray,
    weights: np.ndarray,
    benefit_flags: Sequence[bool] | None = None,
) -> np.ndarray:
    """Compute TOPSIS relative closeness scores C* in [0, 1]."""
    x_mat = np.asarray(decision_matrix, dtype=float)
    w_vec = np.asarray(weights, dtype=float)

    if x_mat.ndim != 2 or x_mat.shape[0] == 0:
        raise ValueError("decision_matrix must be a non-empty 2D array.")
    n_criteria = x_mat.shape[1]
    if w_vec.shape != (n_criteria,):
        raise ValueError(f"weights must have shape ({n_criteria},), got {w_vec.shape}.")

    flags = [True] * n_criteria if benefit_flags is None else list(benefit_flags)
    if len(flags) != n_criteria:
        raise ValueError("benefit_flags length must match number of criteria.")

    norms = np.linalg.norm(x_mat, axis=0)
    safe_norms = np.where(norms > 0.0, norms, 1.0)
    r_mat = np.where(norms > 0.0, x_mat / safe_norms, 0.0)
    v_mat = r_mat * w_vec

    col_max = np.max(v_mat, axis=0)
    col_min = np.min(v_mat, axis=0)
    is_benefit = np.asarray(flags, dtype=bool)
    v_pos = np.where(is_benefit, col_max, col_min)
    v_neg = np.where(is_benefit, col_min, col_max)

    d_pos = np.linalg.norm(v_mat - v_pos, axis=1)
    d_neg = np.linalg.norm(v_mat - v_neg, axis=1)
    denom = d_pos + d_neg
    closeness = np.where(denom > 0.0, d_neg / denom, 0.0)
    return np.clip(closeness, 0.0, 1.0)


def classify_conservation_zones(
    ecological_scores: np.ndarray,
    pressure_scores: np.ndarray,
    pressure_weight: float,
    e_high: float = 0.59,
    e_mid: float = 0.35,
) -> tuple[list[str], dict[str, float]]:
    """Assign TURMEPA-MCBU 4 conservation classes on Ecological Value x Human Pressure axes."""
    p_high = float(np.clip(0.55 - 0.30 * (pressure_weight - 0.25), 0.35, 0.75))
    classes: list[str] = []

    for eco_val, press_val in zip(ecological_scores, pressure_scores):
        if eco_val >= e_high and press_val >= p_high:
            classes.append("critical_intervention")
        elif eco_val >= e_high:
            classes.append("absolute_protection")
        elif eco_val >= e_mid:
            classes.append("high_protection")
        else:
            classes.append("restoration_priority")

    thresholds = {
        "e_high": float(e_high),
        "e_mid": float(e_mid),
        "p_high": round(p_high, 4),
    }
    return classes, thresholds


def run_mcdm_analysis(
    stations_df: pd.DataFrame,
    weights: Mapping[str, float] | None = None,
    ahp_preset: str | None = "balanced",
) -> MCDMResult:
    """Run AHP/slider weighting, TOPSIS priority scoring, and 4-class zone assignment."""
    if stations_df.empty:
        raise ValueError("stations_df must not be empty.")

    ahp_result: AHPResult | None = None
    if weights is not None:
        resolved_weights = normalize_weights(weights, CRITERIA_ORDER)
    else:
        preset_key = ahp_preset or "balanced"
        if preset_key not in AHP_PRESETS:
            raise ValueError(
                f"Unknown ahp_preset '{preset_key}'. Available: {sorted(AHP_PRESETS)}"
            )
        ahp_result = compute_ahp_weights(AHP_PRESETS[preset_key], CRITERIA_ORDER)
        resolved_weights = ahp_result.weights

    df = stations_df.copy()
    df.loc[:, "habitat_area_continuity"] = compute_habitat_area_continuity_score(df)

    decision_mat = np.column_stack(
        [
            df["habitat_area_continuity"].to_numpy(dtype=float),
            df["juvenile_ratio"].to_numpy(dtype=float),
            df["blue_carbon_tco2_yr"].to_numpy(dtype=float),
            df["anchoring_pressure_idx"].to_numpy(dtype=float),
        ]
    )
    weight_vec = np.array([resolved_weights[c] for c in CRITERIA_ORDER], dtype=float)
    priority_scores = compute_topsis_scores(decision_mat, weight_vec)

    eco_sum = sum(resolved_weights[c] for c in ECOLOGICAL_CRITERIA)
    if eco_sum > 0.0:
        eco_weights = {c: resolved_weights[c] / eco_sum for c in ECOLOGICAL_CRITERIA}
    else:
        eco_weights = {c: 1.0 / len(ECOLOGICAL_CRITERIA) for c in ECOLOGICAL_CRITERIA}

    eco_mat = decision_mat[:, :3]
    eco_weight_vec = np.array([eco_weights[c] for c in ECOLOGICAL_CRITERIA], dtype=float)
    ecological_scores = compute_topsis_scores(eco_mat, eco_weight_vec)

    pressure_scores = np.clip(df["anchoring_pressure_idx"].to_numpy(dtype=float) / 100.0, 0.0, 1.0)
    classes, thresholds = classify_conservation_zones(
        ecological_scores=ecological_scores,
        pressure_scores=pressure_scores,
        pressure_weight=resolved_weights["anchoring_pressure"],
    )

    df.loc[:, "ecological_value_score"] = np.round(ecological_scores, 4)
    df.loc[:, "pressure_score"] = np.round(pressure_scores, 4)
    df.loc[:, "priority_score"] = np.round(priority_scores, 4)
    df.loc[:, "conservation_class"] = classes

    df = df.sort_values(
        by=["priority_score", "station_id"],
        ascending=[False, True],
    ).reset_index(drop=True)
    df.loc[:, "rank"] = np.arange(1, len(df) + 1, dtype=int)

    return MCDMResult(
        scored_stations=df,
        weights=resolved_weights,
        ecological_weights=eco_weights,
        thresholds=thresholds,
        ahp_result=ahp_result,
    )


def run_weight_sensitivity(
    stations_df: pd.DataFrame,
    target_criterion: str,
    base_weights: Mapping[str, float] | None = None,
    weight_grid: Sequence[float] = (0.05, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65),
) -> pd.DataFrame:
    """Sweep one criterion weight across weight_grid while proportionally rescaling others."""
    if target_criterion not in CRITERIA_ORDER:
        raise ValueError(f"target_criterion must be one of {CRITERIA_ORDER}, got '{target_criterion}'.")

    if base_weights is None:
        base_norm = compute_ahp_weights(AHP_PRESETS["balanced"], CRITERIA_ORDER).weights
    else:
        base_norm = normalize_weights(base_weights, CRITERIA_ORDER)

    other_criteria = [c for c in CRITERIA_ORDER if c != target_criterion]
    other_sum = sum(base_norm[c] for c in other_criteria)

    records: list[dict[str, object]] = []
    for w_target in weight_grid:
        w_val = float(w_target)
        if not 0.0 <= w_val <= 1.0:
            raise ValueError(f"Weight grid values must lie in [0, 1], got {w_val}.")

        rem = 1.0 - w_val
        step_weights: dict[str, float] = {target_criterion: w_val}
        if other_sum > 0.0:
            for c in other_criteria:
                step_weights[c] = rem * (base_norm[c] / other_sum)
        else:
            equal_other = rem / len(other_criteria)
            for c in other_criteria:
                step_weights[c] = equal_other

        res = run_mcdm_analysis(stations_df, weights=step_weights)
        for _, row in res.scored_stations.iterrows():
            records.append(
                {
                    "criterion_weight": round(w_val, 4),
                    "station_id": str(row["station_id"]),
                    "station_name": str(row["station_name"]),
                    "region": str(row["region"]),
                    "priority_score": float(row["priority_score"]),
                    "ecological_value_score": float(row["ecological_value_score"]),
                    "rank": int(row["rank"]),
                    "conservation_class": str(row["conservation_class"]),
                }
            )

    return pd.DataFrame(records)


def compute_rank_stability(sensitivity_df: pd.DataFrame) -> pd.DataFrame:
    """Summarize rank range, score volatility, and class shifts from sensitivity output."""
    if sensitivity_df.empty:
        raise ValueError("sensitivity_df must not be empty.")

    summary = (
        sensitivity_df.groupby(["station_id", "station_name", "region"], as_index=False)
        .agg(
            min_rank=("rank", "min"),
            max_rank=("rank", "max"),
            mean_score=("priority_score", "mean"),
            score_std=("priority_score", "std"),
            n_class_changes=("conservation_class", lambda s: max(0, int(s.nunique()) - 1)),
        )
    )
    summary.loc[:, "score_std"] = summary["score_std"].fillna(0.0).round(4)
    summary.loc[:, "mean_score"] = summary["mean_score"].round(4)
    summary.loc[:, "rank_range"] = summary["max_rank"] - summary["min_rank"]
    summary = summary.sort_values(
        by=["rank_range", "score_std", "station_id"],
        ascending=[False, False, True],
    ).reset_index(drop=True)
    return summary
