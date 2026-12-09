"""Restoration Portfolio tab: 0-1 Knapsack & Pareto frontier with 30/70 split-screen."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src.models.portfolio import (
    DEFAULT_LAMBDA_PINNA,
    DEFAULT_PARETO_POINTS,
    DEFAULT_PORTFOLIO_BUDGET_TL,
    ParetoFrontierResult,
    PortfolioResult,
    compute_budget_impact_curve,
    compute_pareto_frontier,
    solve_portfolio_weighted,
)
from src.ui.components import (
    INTERVENTION_TYPE_COLORS,
    format_number,
    format_tl,
    render_kpi_row,
)
from src.ui.i18n import (
    DEFAULT_LANGUAGE,
    intervention_type_label,
    region_label,
    scale_tier_label,
    t,
)


@st.cache_data(show_spinner=False)
def _cached_solve_portfolio(
    interventions_df: pd.DataFrame,
    budget_tl: float,
    lambda_pinna: float,
    enforce_prerequisites: bool,
    enforce_region_type_exclusivity: bool,
) -> PortfolioResult:
    """Solve and cache the weighted 0-1 Knapsack portfolio optimization."""
    return solve_portfolio_weighted(
        interventions_df=interventions_df,
        budget_tl=budget_tl,
        lambda_pinna=lambda_pinna,
        enforce_prerequisites=enforce_prerequisites,
        enforce_region_type_exclusivity=enforce_region_type_exclusivity,
    )


@st.cache_data(show_spinner=False)
def _cached_pareto_frontier(
    interventions_df: pd.DataFrame,
    budget_tl: float,
    enforce_prerequisites: bool,
    enforce_region_type_exclusivity: bool,
    n_points: int = DEFAULT_PARETO_POINTS,
) -> ParetoFrontierResult:
    """Compute and cache the epsilon-constraint non-dominated Pareto frontier."""
    return compute_pareto_frontier(
        interventions_df=interventions_df,
        budget_tl=budget_tl,
        n_points=n_points,
        enforce_prerequisites=enforce_prerequisites,
        enforce_region_type_exclusivity=enforce_region_type_exclusivity,
    )


@st.cache_data(show_spinner=False)
def _cached_budget_curve(
    interventions_df: pd.DataFrame,
    lambda_pinna: float,
    enforce_prerequisites: bool,
    enforce_region_type_exclusivity: bool,
    n_steps: int = 10,
) -> pd.DataFrame:
    """Compute and cache the Budget vs. Ecological Impact curve."""
    return compute_budget_impact_curve(
        interventions_df=interventions_df,
        lambda_pinna=lambda_pinna,
        enforce_prerequisites=enforce_prerequisites,
        enforce_region_type_exclusivity=enforce_region_type_exclusivity,
        n_steps=n_steps,
    )


def build_pareto_figure(
    pareto_res: ParetoFrontierResult,
    selected_res: PortfolioResult,
    lang: str = DEFAULT_LANGUAGE,
) -> go.Figure:
    """Plot Pinna vs. Blue Carbon Pareto frontier without placeholder lambda_pinna in hover."""
    pts = pareto_res.points_df.sort_values(
        by=["blue_carbon_tco2_yr", "protected_pinna"],
        ascending=[True, False],
    ).reset_index(drop=True)

    fig = go.Figure()

    cost_labels = [format_tl(float(c), lang) for c in pts["total_cost_tl"]]
    filt_labels = [format_number(float(f), 0, lang) for f in pts["saved_filtration_m3_yr"]]
    customdata = list(
        zip(
            pts["point_id"],
            cost_labels,
            filt_labels,
            pts["n_packages"],
            pts["n_regions_covered"],
        )
    )

    fig.add_trace(
        go.Scatter(
            x=pts["blue_carbon_tco2_yr"],
            y=pts["protected_pinna"],
            mode="lines+markers",
            name=t("portfolio_pareto_frontier_trace", lang),
            line={"color": "#0D9488", "width": 2.5},
            marker={"size": 9, "color": "#0D9488", "line": {"width": 1.2, "color": "#FFFFFF"}},
            customdata=customdata,
            hovertemplate=(
                f"<b>{t('col_point_id', lang)} #%{{customdata[0]}}</b><br>"
                f"{t('portfolio_pareto_axis_y', lang)}: %{{y:,d}}<br>"
                f"{t('portfolio_pareto_axis_x', lang)}: %{{x:.2f}}<br>"
                f"{t('col_cost_tl', lang)}: %{{customdata[1]}}<br>"
                f"{t('col_saved_filtration', lang)}: %{{customdata[2]}} m³/yr<br>"
                f"{t('col_n_packages', lang)}: %{{customdata[3]}} | "
                f"{t('col_n_regions', lang)}: %{{customdata[4]}}"
                "<extra></extra>"
            ),
        )
    )

    lam_str = format_number(selected_res.lambda_pinna, 2, lang)
    sel_cost_str = format_tl(selected_res.total_cost_tl, lang)
    sel_filt_str = format_number(selected_res.saved_filtration_m3_yr, 0, lang)
    fig.add_trace(
        go.Scatter(
            x=[selected_res.total_blue_carbon_tco2_yr],
            y=[selected_res.total_protected_pinna],
            mode="markers",
            name=t("portfolio_pareto_selected_trace", lang, lam=lam_str),
            marker={
                "symbol": "star",
                "size": 17,
                "color": "#DC2626",
                "line": {"width": 1.5, "color": "#FFFFFF"},
            },
            customdata=[[sel_cost_str, sel_filt_str, selected_res.n_packages, lam_str]],
            hovertemplate=(
                f"<b>{t('portfolio_pareto_selected_trace', lang, lam=lam_str)}</b><br>"
                f"{t('portfolio_pareto_axis_y', lang)}: %{{y:,d}}<br>"
                f"{t('portfolio_pareto_axis_x', lang)}: %{{x:.2f}}<br>"
                f"{t('col_cost_tl', lang)}: %{{customdata[0]}}<br>"
                f"{t('col_saved_filtration', lang)}: %{{customdata[1]}} m³/yr<br>"
                f"{t('col_n_packages', lang)}: %{{customdata[2]}}"
                "<extra></extra>"
            ),
        )
    )

    fig.update_layout(
        title=t("portfolio_pareto_title", lang),
        xaxis_title=t("portfolio_pareto_axis_x", lang),
        yaxis_title=t("portfolio_pareto_axis_y", lang),
        font={"family": "Inter, sans-serif", "color": "#0F2942"},
        legend={"orientation": "h", "yanchor": "bottom", "y": -0.20, "xanchor": "center", "x": 0.5},
        margin={"l": 50, "r": 20, "t": 48, "b": 70},
        height=470,
        template="plotly_white",
    )
    return fig


def build_budget_impact_figure(
    curve_df: pd.DataFrame,
    current_budget_tl: float,
    lang: str = DEFAULT_LANGUAGE,
) -> go.Figure:
    """Plot dual-axis Budget vs. Pinna & Blue Carbon ecological impact curve."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    budgets_m = curve_df["budget_tl"].astype(float) / 1_000_000.0

    fig.add_trace(
        go.Scatter(
            x=budgets_m,
            y=curve_df["protected_pinna"],
            mode="lines+markers",
            name=t("portfolio_budget_axis_y1", lang),
            line={"color": "#0F2942", "width": 2.5},
            marker={"size": 7},
            hovertemplate=(
                f"{t('portfolio_budget_axis_x', lang)}: %{{x:.2f}} M TL<br>"
                f"{t('portfolio_budget_axis_y1', lang)}: %{{y:,d}}"
                "<extra></extra>"
            ),
        ),
        secondary_y=False,
    )

    fig.add_trace(
        go.Scatter(
            x=budgets_m,
            y=curve_df["blue_carbon_tco2_yr"],
            mode="lines+markers",
            name=t("portfolio_budget_axis_y2", lang),
            line={"color": "#0D9488", "width": 2.5, "dash": "dot"},
            marker={"size": 7, "symbol": "diamond"},
            hovertemplate=(
                f"{t('portfolio_budget_axis_x', lang)}: %{{x:.2f}} M TL<br>"
                f"{t('portfolio_budget_axis_y2', lang)}: %{{y:.2f}}"
                "<extra></extra>"
            ),
        ),
        secondary_y=True,
    )

    fig.add_vline(
        x=float(current_budget_tl) / 1_000_000.0,
        line_dash="dash",
        line_color="#D97706",
        annotation_text=t(
            "portfolio_budget_current_line",
            lang,
            budget=format_tl(current_budget_tl, lang),
        ),
        annotation_position="top left",
    )

    fig.update_xaxes(title_text=t("portfolio_budget_axis_x", lang))
    fig.update_yaxes(title_text=t("portfolio_budget_axis_y1", lang), secondary_y=False)
    fig.update_yaxes(title_text=t("portfolio_budget_axis_y2", lang), secondary_y=True)
    fig.update_layout(
        title=t("portfolio_budget_curve_title", lang),
        font={"family": "Inter, sans-serif", "color": "#0F2942"},
        legend={"orientation": "h", "yanchor": "bottom", "y": -0.20, "xanchor": "center", "x": 0.5},
        margin={"l": 50, "r": 50, "t": 48, "b": 70},
        height=470,
        template="plotly_white",
    )
    return fig


def build_cost_breakdown_figures(
    selected_res: PortfolioResult,
    lang: str = DEFAULT_LANGUAGE,
) -> tuple[go.Figure, go.Figure]:
    """Build cost-by-intervention-type and cost-by-region Plotly bar figures."""
    type_items = sorted(selected_res.cost_by_type.items(), key=lambda kv: kv[1], reverse=True)
    type_labels = [intervention_type_label(k, lang) for k, _ in type_items]
    type_vals = [float(v) for _, v in type_items]
    type_colors = [INTERVENTION_TYPE_COLORS.get(k, "#0D9488") for k, _ in type_items]

    fig_type = go.Figure(
        go.Bar(
            x=type_labels,
            y=type_vals,
            marker_color=type_colors,
            text=[format_tl(v, lang) for v in type_vals],
            textposition="auto",
            hovertemplate="%{x}<br>%{text}<extra></extra>",
        )
    )
    fig_type.update_layout(
        title=t("portfolio_breakdown_type_title", lang),
        yaxis_title=t("col_cost_tl", lang),
        font={"family": "Inter, sans-serif", "color": "#0F2942"},
        margin={"l": 48, "r": 16, "t": 48, "b": 55},
        height=430,
        template="plotly_white",
    )

    reg_items = sorted(selected_res.cost_by_region.items(), key=lambda kv: kv[1], reverse=False)
    reg_labels = [region_label(k, lang) for k, _ in reg_items]
    reg_vals = [float(v) for _, v in reg_items]

    fig_region = go.Figure(
        go.Bar(
            x=reg_vals,
            y=reg_labels,
            orientation="h",
            marker_color="#0F4C81",
            text=[format_tl(v, lang) for v in reg_vals],
            textposition="auto",
            hovertemplate="%{y}<br>%{text}<extra></extra>",
        )
    )
    fig_region.update_layout(
        title=t("portfolio_breakdown_region_title", lang),
        xaxis_title=t("col_cost_tl", lang),
        font={"family": "Inter, sans-serif", "color": "#0F2942"},
        margin={"l": 120, "r": 20, "t": 48, "b": 48},
        height=430,
        template="plotly_white",
    )
    return fig_type, fig_region


def _build_selected_packages_table(df: pd.DataFrame, lang: str) -> pd.DataFrame:
    """Format selected restoration/conservation packages with localized labels."""
    return pd.DataFrame(
        {
            t("col_package_id", lang): df["package_id"],
            t("col_region", lang): [region_label(str(r), lang) for r in df["region"]],
            t("col_station_id", lang): df["station_id"],
            t("col_intervention_type", lang): [
                intervention_type_label(str(it), lang) for it in df["intervention_type"]
            ],
            t("col_scale_tier", lang): [scale_tier_label(str(st_tier), lang) for st_tier in df["scale_tier"]],
            t("col_cost_tl", lang): [format_tl(float(c), lang) for c in df["cost_tl"]],
            t("col_pinna_count", lang): df["protected_pinna"].astype(int),
            t("col_blue_carbon", lang): df["blue_carbon_tco2_yr"].round(2),
            t("col_duration_months", lang): df["duration_months"].astype(int),
            t("col_prerequisite", lang): [
                str(req).strip() if str(req).strip() else t("none_label", lang)
                for req in df["requires_package_id"]
            ],
        }
    )


def render_portfolio_tab(
    interventions_df: pd.DataFrame,
    lang: str = DEFAULT_LANGUAGE,
) -> None:
    """Render Restoration Portfolio & Pareto in a 30/70 split-screen layout."""
    ctrl_col, viz_col = st.columns([3, 7], gap="large")

    with ctrl_col:
        with st.container(border=True):
            st.subheader(t("portfolio_controls_title", lang), help=t("portfolio_controls_help", lang))
            budget_tl = float(
                st.slider(
                    t("portfolio_budget_label", lang),
                    min_value=0,
                    max_value=28_000_000,
                    value=int(DEFAULT_PORTFOLIO_BUDGET_TL),
                    step=500_000,
                    format="%d TL",
                    key="portfolio_budget_tl",
                    help=t("portfolio_budget_help", lang),
                )
            )
            lambda_pinna = float(
                st.slider(
                    t("portfolio_lambda_label", lang),
                    min_value=0.0,
                    max_value=1.0,
                    value=float(DEFAULT_LAMBDA_PINNA),
                    step=0.05,
                    help=t("portfolio_lambda_help", lang),
                    key="portfolio_lambda_pinna",
                )
            )
            enforce_prereq = bool(
                st.toggle(
                    t("portfolio_prereq_label", lang),
                    value=True,
                    key="portfolio_enforce_prereq",
                    help=t("portfolio_prereq_help", lang),
                )
            )
            enforce_excl = bool(
                st.toggle(
                    t("portfolio_exclusivity_label", lang),
                    value=True,
                    key="portfolio_enforce_excl",
                    help=t("portfolio_exclusivity_help", lang),
                )
            )

    selected_res = _cached_solve_portfolio(
        interventions_df=interventions_df,
        budget_tl=budget_tl,
        lambda_pinna=lambda_pinna,
        enforce_prerequisites=enforce_prereq,
        enforce_region_type_exclusivity=enforce_excl,
    )
    pareto_res = _cached_pareto_frontier(
        interventions_df=interventions_df,
        budget_tl=budget_tl,
        enforce_prerequisites=enforce_prereq,
        enforce_region_type_exclusivity=enforce_excl,
        n_points=DEFAULT_PARETO_POINTS,
    )
    budget_curve_df = _cached_budget_curve(
        interventions_df=interventions_df,
        lambda_pinna=lambda_pinna,
        enforce_prerequisites=enforce_prereq,
        enforce_region_type_exclusivity=enforce_excl,
        n_steps=10,
    )

    with viz_col:
        render_kpi_row(
            [
                {
                    "label": t("portfolio_kpi_cost", lang),
                    "value": format_tl(selected_res.total_cost_tl, lang),
                    "delta": t(
                        "portfolio_kpi_cost_sub",
                        lang,
                        pct=format_number(selected_res.budget_utilization_pct, 1, lang),
                        rem=format_tl(selected_res.remaining_budget_tl, lang),
                    ),
                    "help": t("portfolio_kpi_cost_help", lang),
                },
                {
                    "label": t("portfolio_kpi_pinna", lang),
                    "value": format_number(selected_res.total_protected_pinna, 0, lang),
                    "delta": t(
                        "portfolio_kpi_pinna_sub",
                        lang,
                        filt=format_number(selected_res.saved_filtration_m3_yr, 0, lang),
                    ),
                    "help": t("portfolio_kpi_pinna_help", lang),
                },
                {
                    "label": t("portfolio_kpi_carbon", lang),
                    "value": f"{format_number(selected_res.total_blue_carbon_tco2_yr, 2, lang)} tCO₂/yr",
                    "delta": t(
                        "portfolio_kpi_carbon_sub",
                        lang,
                        score=format_number(selected_res.normalized_carbon_score, 2, lang),
                    ),
                    "help": t("portfolio_kpi_carbon_help", lang),
                },
                {
                    "label": t("portfolio_kpi_packages", lang),
                    "value": f"{selected_res.n_packages} / {selected_res.n_regions_covered}",
                    "delta": t(
                        "portfolio_kpi_packages_sub",
                        lang,
                        score=format_number(selected_res.composite_score, 3, lang),
                        sec=format_number(selected_res.solve_time_s, 2, lang),
                    ),
                    "help": t("portfolio_kpi_packages_help", lang),
                },
            ]
        )

        with st.container(border=True):
            view_pareto, view_budget, view_breakdown = st.tabs(
                [
                    t("portfolio_view_pareto", lang),
                    t("portfolio_view_budget", lang),
                    t("portfolio_view_breakdown", lang),
                ]
            )
            with view_pareto:
                fig_pareto = build_pareto_figure(pareto_res, selected_res, lang=lang)
                st.plotly_chart(fig_pareto, width="stretch", key=f"portfolio_pareto_{lang}")
            with view_budget:
                fig_curve = build_budget_impact_figure(budget_curve_df, budget_tl, lang=lang)
                st.plotly_chart(fig_curve, width="stretch", key=f"portfolio_budget_curve_{lang}")
            with view_breakdown:
                if selected_res.selected_packages.empty:
                    st.info(t("portfolio_empty_selection", lang))
                else:
                    fig_type, fig_region = build_cost_breakdown_figures(selected_res, lang=lang)
                    b_left, b_right = st.columns(2)
                    with b_left:
                        st.plotly_chart(fig_type, width="stretch", key=f"portfolio_type_bar_{lang}")
                    with b_right:
                        st.plotly_chart(fig_region, width="stretch", key=f"portfolio_region_bar_{lang}")

        with st.expander(
            t("portfolio_table_expander", lang, n=selected_res.n_packages),
            expanded=False,
        ):
            if selected_res.selected_packages.empty:
                st.info(t("portfolio_empty_selection", lang))
            else:
                st.dataframe(
                    _build_selected_packages_table(selected_res.selected_packages, lang),
                    width="stretch",
                    hide_index=True,
                )
