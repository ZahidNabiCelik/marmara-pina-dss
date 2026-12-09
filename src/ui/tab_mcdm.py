"""Conservation Priority tab: AHP + TOPSIS scoring, 30/70 split-screen layout."""

from __future__ import annotations

import html
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.models.mcdm import (
    AHP_PRESETS,
    AHPResult,
    CONSERVATION_CLASSES,
    CRITERIA_ORDER,
    MCDMResult,
    compute_ahp_weights,
    compute_rank_stability,
    run_mcdm_analysis,
    run_weight_sensitivity,
)
from src.ui.components import (
    CONSERVATION_CLASS_COLORS,
    EDITORIAL_CHART_PALETTE,
    PLOTLY_CHART_CONFIG,
    apply_editorial_plotly_theme,
    format_normalized_weights_summary,
    format_number,
    render_csv_download_button,
    render_kpi_row,
    sanitize_canonical_state,
)
from src.ui.i18n import (
    DEFAULT_LANGUAGE,
    ahp_preset_label,
    conservation_class_label,
    criterion_help,
    criterion_label,
    region_label,
    seagrass_label,
    t,
)
from src.ui.maps import build_mcdm_map, render_folium_map


@st.cache_data(show_spinner=False)
def _cached_ahp_preset(preset_key: str) -> AHPResult:
    """Compute and cache eigenvector weights and CR for a predefined AHP preset."""
    return compute_ahp_weights(AHP_PRESETS[preset_key], CRITERIA_ORDER)


@st.cache_data(show_spinner=False)
def _cached_mcdm_analysis(
    stations_df: pd.DataFrame,
    weights_items: tuple[tuple[str, float], ...],
) -> MCDMResult:
    """Run and cache MCDM scoring for a normalized weight tuple."""
    return run_mcdm_analysis(stations_df, weights=dict(weights_items))


@st.cache_data(show_spinner=False)
def _cached_weight_sensitivity(
    stations_df: pd.DataFrame,
    target_criterion: str,
    base_weights_items: tuple[tuple[str, float], ...],
) -> pd.DataFrame:
    """Run and cache single-criterion weight sensitivity sweep."""
    return run_weight_sensitivity(
        stations_df=stations_df,
        target_criterion=target_criterion,
        base_weights=dict(base_weights_items),
    )


def _sync_sliders_from_preset(preset_key: str) -> None:
    """Update criterion weight slider values in session_state from a canonical AHP preset."""
    ahp_res = _cached_ahp_preset(preset_key)
    for crit in CRITERIA_ORDER:
        st.session_state[f"mcdm_slider_{crit}"] = round(ahp_res.weights[crit] * 100.0, 1)


def _on_preset_change(widget_key: str) -> None:
    """Validate selected preset key, store canonical code, and sync sliders."""
    preset_keys = list(AHP_PRESETS.keys())
    raw = st.session_state.get(widget_key)
    if raw in preset_keys:
        canonical = str(raw)
    else:
        canonical = sanitize_canonical_state("mcdm_preset_code", preset_keys, "balanced")
        st.session_state[widget_key] = canonical
    st.session_state["mcdm_preset_code"] = canonical
    _sync_sliders_from_preset(canonical)


def _on_sensitivity_criterion_change(widget_key: str) -> None:
    """Validate selected sensitivity criterion key and guard against segmented_control None."""
    crit_keys = list(CRITERIA_ORDER)
    raw = st.session_state.get(widget_key)
    if raw in crit_keys:
        st.session_state["mcdm_sensitivity_criterion_code"] = str(raw)
    else:
        fallback = sanitize_canonical_state(
            "mcdm_sensitivity_criterion_code",
            crit_keys,
            CRITERIA_ORDER[0],
        )
        st.session_state[widget_key] = fallback


def _init_mcdm_session_state() -> str:
    """Initialize canonical preset and slider keys in session_state safely."""
    preset_keys = list(AHP_PRESETS.keys())
    canonical_preset = sanitize_canonical_state("mcdm_preset_code", preset_keys, "balanced")
    sanitize_canonical_state(
        "mcdm_sensitivity_criterion_code",
        list(CRITERIA_ORDER),
        CRITERIA_ORDER[0],
    )
    ahp_res = _cached_ahp_preset(canonical_preset)
    for crit in CRITERIA_ORDER:
        key = f"mcdm_slider_{crit}"
        if key not in st.session_state:
            st.session_state[key] = round(ahp_res.weights[crit] * 100.0, 1)
    return canonical_preset


def get_active_mcdm_weights_tuple() -> tuple[tuple[str, float], ...]:
    """Return normalized MCDM weights tuple from session_state or active AHP preset."""
    canonical_preset = sanitize_canonical_state(
        "mcdm_preset_code",
        list(AHP_PRESETS.keys()),
        "balanced",
    )
    if all(f"mcdm_slider_{crit}" in st.session_state for crit in CRITERIA_ORDER):
        raw = {crit: float(st.session_state[f"mcdm_slider_{crit}"]) for crit in CRITERIA_ORDER}
        total = sum(raw.values())
        if total > 0.0:
            return tuple((crit, round(raw[crit] / total, 6)) for crit in CRITERIA_ORDER)
        equal_w = round(1.0 / len(CRITERIA_ORDER), 6)
        return tuple((crit, equal_w) for crit in CRITERIA_ORDER)

    ahp_res = _cached_ahp_preset(canonical_preset)
    return tuple((crit, round(ahp_res.weights[crit], 6)) for crit in CRITERIA_ORDER)


def get_cached_mcdm_result(stations_df: pd.DataFrame) -> MCDMResult:
    """Compute or retrieve the cached MCDMResult for the active MCDM weights."""
    return _cached_mcdm_analysis(stations_df, get_active_mcdm_weights_tuple())


def build_quadrant_scatter_figure(
    result: MCDMResult,
    lang: str = DEFAULT_LANGUAGE,
) -> go.Figure:
    """Build Ecological Value x Human Pressure 4-quadrant Plotly scatter plot."""
    df = result.scored_stations
    e_high = float(result.thresholds["e_high"])
    e_mid = float(result.thresholds["e_mid"])
    p_high = float(result.thresholds["p_high"])

    fig = go.Figure()
    for cls_code in CONSERVATION_CLASSES:
        sub = df.loc[df["conservation_class"] == cls_code]
        if sub.empty:
            continue
        cls_lbl = conservation_class_label(cls_code, lang)
        reg_labels = [region_label(str(r), lang) for r in sub["region"]]
        customdata = list(
            zip(
                sub["station_id"],
                sub["station_name"],
                reg_labels,
                sub["rank"],
                sub["priority_score"],
                sub["pinna_count"],
                sub["blue_carbon_tco2_yr"],
            )
        )
        fig.add_trace(
            go.Scatter(
                x=sub["ecological_value_score"],
                y=sub["pressure_score"],
                mode="markers",
                name=cls_lbl,
                marker={
                    "color": CONSERVATION_CLASS_COLORS[cls_code],
                    "size": [max(10.0, min(28.0, 7.0 + float(p) / 9.0)) for p in sub["pinna_count"]],
                    "line": {"width": 1.4, "color": "#FFFFFF"},
                    "opacity": 0.90,
                },
                customdata=customdata,
                hovertemplate=(
                    "<b>#%{customdata[3]} · %{customdata[0]} — %{customdata[1]}</b><br>"
                    f"{t('col_region', lang)}: %{{customdata[2]}}<br>"
                    f"{t('col_conservation_class', lang)}: {cls_lbl}<br>"
                    f"{t('col_priority_score', lang)}: %{{customdata[4]:.3f}}<br>"
                    f"{t('col_eco_score', lang)}: %{{x:.3f}} | {t('col_pressure_score', lang)}: %{{y:.3f}}<br>"
                    f"{t('col_pinna_count', lang)}: %{{customdata[5]}} | "
                    f"{t('col_blue_carbon', lang)}: %{{customdata[6]:.2f}}"
                    "<extra></extra>"
                ),
            )
        )

    fig.add_vline(x=e_mid, line_dash="dot", line_color="#94A3B8", line_width=1.3)
    fig.add_vline(x=e_high, line_dash="dash", line_color="#0F2942", line_width=1.4)
    fig.add_hline(y=p_high, line_dash="dash", line_color="#DC2626", line_width=1.4)

    fig.add_annotation(
        x=0.96, y=0.97, text=t("mcdm_quad_critical", lang), showarrow=False,
        font={"size": 11, "color": CONSERVATION_CLASS_COLORS["critical_intervention"]},
        xanchor="right", yanchor="top",
    )
    fig.add_annotation(
        x=0.96, y=0.04, text=t("mcdm_quad_absolute", lang), showarrow=False,
        font={"size": 11, "color": CONSERVATION_CLASS_COLORS["absolute_protection"]},
        xanchor="right", yanchor="bottom",
    )
    fig.add_annotation(
        x=(e_mid + e_high) / 2.0, y=0.97, text=t("mcdm_quad_high", lang), showarrow=False,
        font={"size": 11, "color": CONSERVATION_CLASS_COLORS["high_protection"]},
        xanchor="center", yanchor="top",
    )
    fig.add_annotation(
        x=e_mid / 2.0, y=0.97, text=t("mcdm_quad_restoration", lang), showarrow=False,
        font={"size": 11, "color": CONSERVATION_CLASS_COLORS["restoration_priority"]},
        xanchor="center", yanchor="top",
    )

    fig.update_layout(
        title={"text": t("mcdm_quadrant_title", lang)},
        xaxis_title=t("mcdm_axis_eco", lang),
        yaxis_title=t("mcdm_axis_pressure", lang),
        xaxis={"range": [0.0, 1.02]},
        yaxis={"range": [0.0, 1.02]},
        legend={"orientation": "h", "yanchor": "bottom", "y": -0.20, "xanchor": "center", "x": 0.5},
        margin={"l": 48, "r": 20, "t": 48, "b": 70},
        height=490,
    )
    return apply_editorial_plotly_theme(fig, hovermode="closest", show_xgrid=True)


def build_sensitivity_figure(
    sensitivity_df: pd.DataFrame,
    target_criterion: str,
    current_weight: float,
    lang: str = DEFAULT_LANGUAGE,
    top_n: int = 8,
) -> go.Figure:
    """Plot smooth priority score trajectories across target criterion weight."""
    mean_scores = (
        sensitivity_df.groupby("station_id", as_index=False)["priority_score"]
        .mean()
        .sort_values("priority_score", ascending=False)
    )
    top_ids = mean_scores["station_id"].head(top_n).tolist()

    fig = go.Figure()
    for idx, sid in enumerate(top_ids):
        sub = sensitivity_df.loc[sensitivity_df["station_id"] == sid].sort_values("criterion_weight")
        sname = str(sub["station_name"].iloc[0])
        color = EDITORIAL_CHART_PALETTE[idx % len(EDITORIAL_CHART_PALETTE)]
        is_top_three = idx < 3
        fig.add_trace(
            go.Scatter(
                x=sub["criterion_weight"],
                y=sub["priority_score"],
                mode="lines+markers",
                name=f"{sid} · {sname}",
                line={
                    "color": color,
                    "width": 2.8 if is_top_three else 1.7,
                    "shape": "spline",
                    "smoothing": 0.6,
                },
                marker={
                    "size": 7 if is_top_three else 5,
                    "color": color,
                    "line": {"width": 1.2, "color": "#FFFFFF"},
                },
                customdata=sub["rank"],
                hovertemplate=(
                    f"<b>{sid} — {sname}</b>: %{{y:.3f}} (#%{{customdata}})"
                    "<extra></extra>"
                ),
            )
        )

    badge_text = t(
        "mcdm_sensitivity_current_weight",
        lang,
        pct=format_number(current_weight * 100.0, 1, lang),
    )
    fig.add_vline(
        x=float(current_weight),
        line_dash="dash",
        line_color="#0D9488",
        line_width=1.6,
        annotation={
            "text": badge_text,
            "bgcolor": "#F0FDFA",
            "bordercolor": "#0D9488",
            "borderwidth": 1,
            "borderpad": 4,
            "yshift": 10,
            "font": {"size": 11, "color": "#0F766E"},
        },
        annotation_position="top right",
    )
    fig.update_layout(
        title={"text": t("mcdm_sensitivity_chart_title", lang)},
        xaxis_title=f"{t('mcdm_sensitivity_axis_x', lang)} ({criterion_label(target_criterion, lang)})",
        yaxis_title=t("mcdm_sensitivity_axis_y", lang),
        margin={"l": 48, "r": 20, "t": 54, "b": 48},
        height=420,
    )
    return apply_editorial_plotly_theme(fig, hovermode="x unified", show_xgrid=False)


def _build_localized_ranking_table(df: pd.DataFrame, lang: str) -> pd.DataFrame:
    """Format Module 1 scored stations dataframe with localized headers and labels."""
    return pd.DataFrame(
        {
            t("col_rank", lang): df["rank"].astype(int),
            t("col_station_id", lang): df["station_id"],
            t("col_station_name", lang): df["station_name"],
            t("col_region", lang): [region_label(str(r), lang) for r in df["region"]],
            t("col_seagrass", lang): [seagrass_label(str(s), lang) for s in df["dominant_seagrass"]],
            t("col_conservation_class", lang): [
                conservation_class_label(str(c), lang) for c in df["conservation_class"]
            ],
            t("col_priority_score", lang): df["priority_score"].round(3),
            t("col_eco_score", lang): df["ecological_value_score"].round(3),
            t("col_pressure_score", lang): df["pressure_score"].round(3),
            t("col_pinna_count", lang): df["pinna_count"].astype(int),
            t("col_juvenile_ratio", lang): df["juvenile_ratio"].round(3),
            t("col_blue_carbon", lang): df["blue_carbon_tco2_yr"].round(2),
            t("col_seagrass_area", lang): df["seagrass_area_m2"].round(0).astype(int),
        }
    )


def render_mcdm_tab(
    stations_df: pd.DataFrame,
    habitats: dict[str, Any],
    lang: str = DEFAULT_LANGUAGE,
) -> MCDMResult:
    """Render Module 1 in a 30/70 split-screen geospatial layout and return MCDMResult."""
    canonical_preset = _init_mcdm_session_state()
    preset_keys = list(AHP_PRESETS.keys())
    preset_widget_key = f"mcdm_preset_{lang}"

    ctrl_col, viz_col = st.columns([3, 7], gap="large")

    with ctrl_col:
        with st.container(border=True):
            st.subheader(t("mcdm_controls_title", lang), help=t("mcdm_controls_help", lang))

            sanitize_canonical_state(preset_widget_key, preset_keys, canonical_preset)
            if st.session_state.get(preset_widget_key) != canonical_preset:
                st.session_state[preset_widget_key] = canonical_preset

            selected_preset_raw = st.selectbox(
                t("mcdm_preset_label", lang),
                options=preset_keys,
                index=preset_keys.index(canonical_preset),
                key=preset_widget_key,
                format_func=lambda code: ahp_preset_label(str(code), lang),
                on_change=_on_preset_change,
                args=(preset_widget_key,),
                help=t("mcdm_preset_help", lang),
            )
            selected_preset = (
                str(selected_preset_raw) if selected_preset_raw in preset_keys else canonical_preset
            )
            st.session_state["mcdm_preset_code"] = selected_preset
            preset_ahp = _cached_ahp_preset(selected_preset)

            raw_weights: dict[str, float] = {}
            for crit in CRITERIA_ORDER:
                raw_weights[crit] = float(
                    st.slider(
                        criterion_label(crit, lang),
                        min_value=0.0,
                        max_value=100.0,
                        step=1.0,
                        key=f"mcdm_slider_{crit}",
                        help=criterion_help(crit, lang),
                    )
                )

            total_raw = sum(raw_weights.values())
            if total_raw <= 0.0:
                st.warning(t("mcdm_zero_weight_warn", lang))
                norm_weights = {crit: 1.0 / len(CRITERIA_ORDER) for crit in CRITERIA_ORDER}
            else:
                norm_weights = {crit: raw_weights[crit] / total_raw for crit in CRITERIA_ORDER}

            norm_summary = format_normalized_weights_summary(norm_weights, CRITERIA_ORDER, lang)
            st.caption(
                t("mcdm_norm_weight", lang, summary=norm_summary),
                help=t("mcdm_sliders_help", lang),
            )

            is_manual = any(
                abs(norm_weights[c] - preset_ahp.weights[c]) > 0.015 for c in CRITERIA_ORDER
            )
            status_lbl = (
                t("mcdm_cr_consistent", lang)
                if preset_ahp.is_consistent
                else t("mcdm_cr_inconsistent", lang)
            )
            badge_txt = (
                f"{status_lbl} · {t('mcdm_cr_manual_tag', lang)}"
                if is_manual
                else status_lbl
            )
            warn_cls = "" if preset_ahp.is_consistent else " cr-warn"
            cr_val_str = format_number(preset_ahp.cr, 4, lang)
            ci_val_str = format_number(preset_ahp.ci, 4, lang)
            lmax_val_str = format_number(preset_ahp.lambda_max, 4, lang)
            ci_tip = html.escape(t("mcdm_ci_tooltip", lang), quote=True)
            lmax_tip = html.escape(t("mcdm_lmax_tooltip", lang), quote=True)

            st.caption(t("mcdm_cr_label", lang), help=t("mcdm_cr_help", lang))
            st.markdown(
                (
                    f'<div class="cr-status-strip{warn_cls}">'
                    '<div class="cr-strip-top">'
                    f'<span>CR = {html.escape(cr_val_str)}</span>'
                    f'<span class="cr-strip-badge">{html.escape(badge_txt)}</span>'
                    "</div>"
                    '<div class="cr-strip-sub">'
                    f'<span class="cr-term" title="{ci_tip}">CI</span>: {html.escape(ci_val_str)} · '
                    f'<span class="cr-term" title="{lmax_tip}">λ_max</span>: {html.escape(lmax_val_str)}'
                    "</div>"
                    "</div>"
                ),
                unsafe_allow_html=True,
            )

    weights_tuple = tuple((crit, round(norm_weights[crit], 6)) for crit in CRITERIA_ORDER)
    mcdm_res = _cached_mcdm_analysis(stations_df, weights_tuple)
    scored_df = mcdm_res.scored_stations

    n_stations = len(scored_df)
    n_regions = int(scored_df["region"].nunique())
    n_critical = int((scored_df["conservation_class"] == "critical_intervention").sum())
    n_absolute = int((scored_df["conservation_class"] == "absolute_protection").sum())
    critical_pct = (100.0 * n_critical / n_stations) if n_stations > 0 else 0.0
    absolute_pct = (100.0 * n_absolute / n_stations) if n_stations > 0 else 0.0
    total_pinna = int(scored_df["pinna_count"].sum())
    total_carbon = float(scored_df["blue_carbon_tco2_yr"].sum())

    with viz_col:
        render_kpi_row(
            [
                {
                    "label": t("mcdm_kpi_stations", lang),
                    "value": format_number(n_stations, 0, lang),
                    "delta": t("mcdm_kpi_stations_sub", lang, n=n_regions),
                    "delta_arrow": "off",
                    "help": t("mcdm_kpi_stations_help", lang),
                },
                {
                    "label": t("mcdm_kpi_critical", lang),
                    "value": format_number(n_critical, 0, lang),
                    "delta": t(
                        "mcdm_kpi_share_sub",
                        lang,
                        pct=format_number(critical_pct, 1, lang),
                    ),
                    "delta_arrow": "off",
                    "help": t("mcdm_kpi_critical_help", lang),
                },
                {
                    "label": t("mcdm_kpi_absolute", lang),
                    "value": format_number(n_absolute, 0, lang),
                    "delta": t(
                        "mcdm_kpi_share_sub",
                        lang,
                        pct=format_number(absolute_pct, 1, lang),
                    ),
                    "delta_arrow": "off",
                    "help": t("mcdm_kpi_absolute_help", lang),
                },
                {
                    "label": t("mcdm_kpi_pinna", lang),
                    "value": format_number(total_pinna, 0, lang),
                    "delta": t(
                        "mcdm_kpi_carbon_sub",
                        lang,
                        carbon=format_number(total_carbon, 1, lang),
                    ),
                    "delta_arrow": "off",
                    "help": t("mcdm_kpi_pinna_carbon_help", lang),
                },
            ]
        )

        with st.container(border=True):
            view_map, view_quad, view_sens, view_table = st.tabs(
                [
                    t("mcdm_view_map", lang),
                    t("mcdm_view_quadrant", lang),
                    t("mcdm_view_sensitivity", lang),
                    t("mcdm_view_table", lang, n=n_stations),
                ]
            )
            with view_map:
                fmap = build_mcdm_map(scored_df, habitats=habitats, lang=lang)
                render_folium_map(fmap, key=f"mcdm_map_{lang}", height=490)
            with view_quad:
                fig_quad = build_quadrant_scatter_figure(mcdm_res, lang=lang)
                st.plotly_chart(
                    fig_quad,
                    width="stretch",
                    config=PLOTLY_CHART_CONFIG,
                    key=f"mcdm_quadrant_{lang}",
                )
            with view_sens:
                crit_keys = list(CRITERIA_ORDER)
                canonical_crit = sanitize_canonical_state(
                    "mcdm_sensitivity_criterion_code",
                    crit_keys,
                    CRITERIA_ORDER[0],
                )
                sens_widget_key = f"mcdm_sensitivity_target_{lang}"
                sanitize_canonical_state(sens_widget_key, crit_keys, canonical_crit)
                if st.session_state.get(sens_widget_key) != canonical_crit:
                    st.session_state[sens_widget_key] = canonical_crit

                selected_crit_raw = st.segmented_control(
                    t("mcdm_sensitivity_criterion_label", lang),
                    options=crit_keys,
                    default=canonical_crit,
                    selection_mode="single",
                    format_func=lambda code: criterion_label(str(code), lang),
                    key=sens_widget_key,
                    on_change=_on_sensitivity_criterion_change,
                    args=(sens_widget_key,),
                    help=t("mcdm_sensitivity_criterion_help", lang),
                    width="stretch",
                )
                target_crit = (
                    str(selected_crit_raw)
                    if selected_crit_raw in crit_keys
                    else canonical_crit
                )
                st.session_state["mcdm_sensitivity_criterion_code"] = target_crit

                sens_df = _cached_weight_sensitivity(stations_df, target_crit, weights_tuple)
                fig_sens = build_sensitivity_figure(
                    sens_df,
                    target_criterion=target_crit,
                    current_weight=norm_weights[target_crit],
                    lang=lang,
                )
                st.plotly_chart(
                    fig_sens,
                    width="stretch",
                    config=PLOTLY_CHART_CONFIG,
                    key=f"mcdm_sensitivity_chart_{lang}",
                )

                stability_df = compute_rank_stability(sens_df)
                stability_display = pd.DataFrame(
                    {
                        t("col_station_id", lang): stability_df["station_id"],
                        t("col_station_name", lang): stability_df["station_name"],
                        t("col_region", lang): [
                            region_label(str(r), lang) for r in stability_df["region"]
                        ],
                        t("col_min_rank", lang): stability_df["min_rank"].astype(int),
                        t("col_max_rank", lang): stability_df["max_rank"].astype(int),
                        t("col_rank_range", lang): stability_df["rank_range"].astype(int),
                        t("col_mean_score", lang): stability_df["mean_score"].round(3),
                        t("col_score_std", lang): stability_df["score_std"].round(4),
                        t("col_class_changes", lang): stability_df["n_class_changes"].astype(int),
                    }
                )
                with st.expander(t("mcdm_stability_expander", lang), expanded=False):
                    st.dataframe(stability_display, width="stretch", hide_index=True)

            with view_table:
                ranking_display = _build_localized_ranking_table(scored_df, lang)
                render_csv_download_button(
                    ranking_display,
                    filename="marmara_pina_priority_ranking.csv",
                    key=f"mcdm_csv_{lang}",
                    lang=lang,
                )
                st.dataframe(ranking_display, width="stretch", height=440, hide_index=True)

    return mcdm_res
