"""Eco-Mooring Placement tab: MCLP optimization with 30/70 split-screen layout."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from src.models.eco_mooring import (
    DEFAULT_COVERAGE_RADIUS_M,
    DEFAULT_MIN_SPACING_M,
    DEFAULT_MOORING_BUDGET_TL,
    DEFAULT_MOORING_K_MAX,
    VALID_WEIGHT_MODES,
    EcoMooringResult,
    solve_eco_mooring_mclp,
)
from src.ui.components import (
    format_approx_eur,
    format_number,
    format_tl,
    render_budget_currency_ribbon,
    render_csv_download_button,
    render_kpi_row,
    sanitize_canonical_state,
)
from src.ui.i18n import DEFAULT_LANGUAGE, region_label, t, weight_mode_label
from src.ui.maps import build_mooring_map, render_folium_map
from src.ui.tab_mcdm import get_cached_mcdm_result


@st.cache_data(show_spinner=False)
def _cached_solve_mooring(
    stations_df: pd.DataFrame,
    candidates_df: pd.DataFrame,
    budget_tl: float,
    k_max: int,
    coverage_radius_m: float,
    min_spacing_m: float,
    weight_mode: str,
) -> EcoMooringResult:
    """Solve and cache the Eco-Mooring MCLP optimization model."""
    return solve_eco_mooring_mclp(
        stations_df=stations_df,
        candidates_df=candidates_df,
        budget_tl=budget_tl,
        k_max=k_max,
        coverage_radius_m=coverage_radius_m,
        min_spacing_m=min_spacing_m,
        weight_mode=weight_mode,
    )


def _build_selected_buoys_table(selected_df: pd.DataFrame, lang: str) -> pd.DataFrame:
    """Format selected eco-mooring buoys table with localized columns and regions."""
    return pd.DataFrame(
        {
            t("col_candidate_id", lang): selected_df["candidate_id"],
            t("col_region", lang): [region_label(str(r), lang) for r in selected_df["region"]],
            t("col_nearest_station", lang): selected_df["nearest_station_id"],
            t("col_depth_m", lang): selected_df["depth_m"].round(1),
            t("col_install_cost_tl", lang): [
                format_tl(float(c), lang) for c in selected_df["install_cost_tl"]
            ],
            t("col_boat_capacity", lang): selected_df["boat_capacity"].astype(int),
            t("col_n_covered", lang): selected_df["n_covered_stations"].astype(int),
            t("col_covered_ids", lang): [
                ", ".join(ids) if ids else t("none_label", lang)
                for ids in selected_df["covered_station_ids"]
            ],
        }
    )


def _build_station_coverage_table(cov_df: pd.DataFrame, lang: str) -> pd.DataFrame:
    """Format full station coverage status table with localized headers."""
    return pd.DataFrame(
        {
            t("col_station_id", lang): cov_df["station_id"],
            t("col_station_name", lang): cov_df["station_name"],
            t("col_region", lang): [region_label(str(r), lang) for r in cov_df["region"]],
            t("col_is_covered", lang): [
                t("yes_label", lang) if bool(v) else t("no_label", lang)
                for v in cov_df["is_covered"]
            ],
            t("col_pinna_count", lang): cov_df["pinna_count"].astype(int),
            t("col_demand_weight", lang): cov_df["demand_weight"].round(3),
            t("col_prevented_loss", lang): cov_df["prevented_annual_pinna_loss"].round(2),
            t("col_saved_filtration", lang): cov_df["saved_filtration_m3_yr"].round(1),
            t("col_covering_buoys", lang): [
                ", ".join(ids) if ids else t("none_label", lang)
                for ids in cov_df["covering_candidate_ids"]
            ],
        }
    )


def _on_weight_mode_change(widget_key: str) -> None:
    """Validate selected demand weight mode key and persist canonical code."""
    mode_keys = list(VALID_WEIGHT_MODES)
    raw = st.session_state.get(widget_key)
    if raw in mode_keys:
        st.session_state["mooring_weight_mode_code"] = str(raw)
    else:
        fallback = sanitize_canonical_state(
            "mooring_weight_mode_code",
            mode_keys,
            VALID_WEIGHT_MODES[0],
        )
        st.session_state[widget_key] = fallback


def render_mooring_tab(
    stations_df: pd.DataFrame,
    candidates_df: pd.DataFrame,
    habitats: dict[str, Any],
    lang: str = DEFAULT_LANGUAGE,
) -> None:
    """Render Eco-Mooring MCLP in a 30/70 split-screen geospatial layout."""
    mode_keys = list(VALID_WEIGHT_MODES)
    canonical_mode = sanitize_canonical_state(
        "mooring_weight_mode_code",
        mode_keys,
        VALID_WEIGHT_MODES[0],
    )
    mode_widget_key = f"mooring_weight_mode_{lang}"

    ctrl_col, viz_col = st.columns([3, 7], gap="large")

    with ctrl_col:
        with st.container(border=True):
            st.subheader(t("mooring_controls_title", lang), help=t("mooring_controls_help", lang))
            budget_tl = float(
                st.slider(
                    t("mooring_budget_label", lang),
                    min_value=0,
                    max_value=10_000_000,
                    value=int(DEFAULT_MOORING_BUDGET_TL),
                    step=250_000,
                    format="%d TL",
                    key="mooring_budget_tl",
                    help=t("mooring_budget_help", lang),
                )
            )
            render_budget_currency_ribbon(budget_tl, lang=lang)

            k_max = int(
                st.slider(
                    t("mooring_kmax_label", lang),
                    min_value=1,
                    max_value=35,
                    value=int(DEFAULT_MOORING_K_MAX),
                    step=1,
                    key="mooring_k_max",
                    help=t("mooring_kmax_help", lang),
                )
            )
            coverage_radius_m = float(
                st.slider(
                    t("mooring_radius_label", lang),
                    min_value=100,
                    max_value=600,
                    value=int(DEFAULT_COVERAGE_RADIUS_M),
                    step=25,
                    key="mooring_coverage_radius_m",
                    help=t("mooring_radius_help", lang),
                )
            )
            min_spacing_m = float(
                st.slider(
                    t("mooring_spacing_label", lang),
                    min_value=0,
                    max_value=250,
                    value=int(DEFAULT_MIN_SPACING_M),
                    step=10,
                    key="mooring_min_spacing_m",
                    help=t("mooring_spacing_help", lang),
                )
            )

            sanitize_canonical_state(mode_widget_key, mode_keys, canonical_mode)
            if st.session_state.get(mode_widget_key) != canonical_mode:
                st.session_state[mode_widget_key] = canonical_mode

            weight_mode_raw = st.selectbox(
                t("mooring_weight_mode_label", lang),
                options=mode_keys,
                index=mode_keys.index(canonical_mode),
                format_func=lambda code: weight_mode_label(str(code), lang),
                key=mode_widget_key,
                on_change=_on_weight_mode_change,
                args=(mode_widget_key,),
                help=t("mooring_weight_mode_help", lang),
            )
            weight_mode = (
                str(weight_mode_raw) if weight_mode_raw in mode_keys else canonical_mode
            )
            st.session_state["mooring_weight_mode_code"] = weight_mode
            if weight_mode == "mcdm_priority":
                st.caption(t("mooring_mcdm_link_caption", lang))

    solver_stations_df = (
        get_cached_mcdm_result(stations_df).scored_stations
        if weight_mode == "mcdm_priority"
        else stations_df
    )
    result = _cached_solve_mooring(
        stations_df=solver_stations_df,
        candidates_df=candidates_df,
        budget_tl=budget_tl,
        k_max=k_max,
        coverage_radius_m=coverage_radius_m,
        min_spacing_m=min_spacing_m,
        weight_mode=weight_mode,
    )
    kpis = result.kpis

    with viz_col:
        render_kpi_row(
            [
                {
                    "label": t("mooring_kpi_pinna", lang),
                    "value": format_number(kpis.protected_pinna_count, 0, lang),
                    "delta": t(
                        "mooring_kpi_pinna_sub",
                        lang,
                        pct=format_number(kpis.pinna_coverage_pct, 1, lang),
                    ),
                    "help": t("mooring_kpi_pinna_help", lang),
                },
                {
                    "label": t("mooring_kpi_filtration", lang),
                    "value": format_number(kpis.saved_filtration_m3_yr, 0, lang),
                    "delta": t("mooring_kpi_filtration_sub", lang),
                    "help": t("mooring_kpi_filtration_help", lang),
                },
                {
                    "label": t("mooring_kpi_prevented_loss", lang),
                    "value": format_number(kpis.prevented_annual_pinna_loss, 1, lang),
                    "delta": t(
                        "mooring_kpi_prevented_sub",
                        lang,
                        filt=format_number(kpis.prevented_loss_filtration_m3_yr, 0, lang),
                    ),
                    "help": t("mooring_kpi_prevented_help", lang),
                },
                {
                    "label": t("mooring_kpi_stations", lang),
                    "value": f"{kpis.n_covered_stations} / {kpis.total_stations}",
                    "delta": t(
                        "mooring_kpi_stations_sub",
                        lang,
                        pct=format_number(kpis.station_coverage_pct, 1, lang),
                    ),
                    "help": t("mooring_kpi_stations_help", lang),
                },
            ]
        )

        render_kpi_row(
            [
                {
                    "label": t("mooring_kpi_buoys", lang),
                    "value": f"{kpis.n_selected_buoys} / {k_max}",
                    "delta": t(
                        "mooring_kpi_buoys_sub",
                        lang,
                        cap=format_number(kpis.total_boat_capacity, 0, lang),
                    ),
                    "help": t("mooring_kpi_buoys_help", lang),
                },
                {
                    "label": t("mooring_kpi_cost", lang),
                    "value": format_number(kpis.total_cost_tl, 0, lang),
                    "delta": t(
                        "mooring_kpi_cost_sub",
                        lang,
                        eur=format_approx_eur(kpis.total_cost_tl, lang),
                        pct=format_number(kpis.budget_utilization_pct, 1, lang),
                    ),
                    "help": t("mooring_kpi_cost_help", lang),
                },
                {
                    "label": t("mooring_kpi_carbon", lang),
                    "value": format_number(kpis.protected_blue_carbon_tco2_yr, 2, lang),
                    "delta": t(
                        "mooring_kpi_carbon_sub",
                        lang,
                        area=format_number(kpis.protected_seagrass_area_m2, 0, lang),
                    ),
                    "help": t("mooring_kpi_carbon_help", lang),
                },
                {
                    "label": t("mooring_kpi_conflicts", lang),
                    "value": format_number(kpis.n_conflict_pairs, 0, lang),
                    "delta": t(
                        "mooring_kpi_conflicts_sub",
                        lang,
                        sec=format_number(result.solve_time_s, 2, lang),
                        status=result.status,
                    ),
                    "help": t("mooring_kpi_conflicts_help", lang),
                },
            ]
        )

        with st.container(border=True):
            view_map, view_buoys, view_cov = st.tabs(
                [
                    t("mooring_view_map", lang),
                    t("mooring_view_buoys", lang, n=kpis.n_selected_buoys),
                    t(
                        "mooring_view_coverage",
                        lang,
                        covered=kpis.n_covered_stations,
                        total=kpis.total_stations,
                    ),
                ]
            )
            with view_map:
                fmap = build_mooring_map(
                    result=result,
                    habitats=habitats,
                    all_candidates=candidates_df,
                    lang=lang,
                )
                render_folium_map(fmap, key=f"mooring_map_{lang}", height=490)

            with view_buoys:
                if result.selected_candidates.empty:
                    st.info(t("mooring_empty_selection", lang))
                else:
                    buoys_display = _build_selected_buoys_table(result.selected_candidates, lang)
                    render_csv_download_button(
                        buoys_display,
                        filename="marmara_pina_selected_buoys.csv",
                        key=f"mooring_buoys_csv_{lang}",
                        lang=lang,
                    )
                    st.dataframe(buoys_display, width="stretch", height=440, hide_index=True)

            with view_cov:
                cov_display = _build_station_coverage_table(result.station_coverage, lang)
                render_csv_download_button(
                    cov_display,
                    filename="marmara_pina_station_coverage.csv",
                    key=f"mooring_cov_csv_{lang}",
                    lang=lang,
                )
                st.dataframe(cov_display, width="stretch", height=440, hide_index=True)
