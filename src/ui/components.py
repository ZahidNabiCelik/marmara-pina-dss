"""Shared corporate palettes, formatters, currency ribbons, Plotly theme, and CSS."""

from __future__ import annotations

import html
from typing import Any, Mapping, Sequence

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.config import (
    APPROX_EUR_TO_TL,
    BLUE_CARBON_RATES_TCO2_PER_HA_YR,
    SCIENTIFIC_CONSTANTS,
    UNIT_COST_ASSUMPTIONS,
)
from src.ui.i18n import (
    DEFAULT_LANGUAGE,
    resolve_language,
    t,
    unit_cost_label,
    unit_cost_notes,
)

CONSERVATION_CLASS_COLORS: dict[str, str] = {
    "critical_intervention": "#DC2626",
    "absolute_protection": "#0F4C81",
    "high_protection": "#0D9488",
    "restoration_priority": "#D97706",
}

SEAGRASS_COLORS: dict[str, str] = {
    "posidonia_oceanica": "#0D9488",
    "mixed_seagrass": "#16A34A",
    "cymodocea_nodosa": "#65A30D",
    "bare_sand": "#CBD5E1",
}

INTERVENTION_TYPE_COLORS: dict[str, str] = {
    "eco_mooring": "#0D9488",
    "seagrass_restoration": "#16A34A",
    "monitoring": "#2563EB",
    "awareness": "#D97706",
}

EDITORIAL_CHART_PALETTE: tuple[str, ...] = (
    "#0F2942",
    "#0D9488",
    "#2563EB",
    "#D97706",
    "#DC2626",
    "#4F46E5",
    "#059669",
    "#64748B",
)

PLOTLY_CHART_CONFIG: dict[str, Any] = {
    "displaylogo": False,
    "responsive": True,
    "modeBarButtonsToRemove": [
        "select2d",
        "lasso2d",
        "zoomIn2d",
        "zoomOut2d",
        "autoScale2d",
        "toggleSpikelines",
    ],
}


def sanitize_canonical_state(
    state_key: str,
    valid_options: Sequence[str],
    default: str,
) -> str:
    """Ensure st.session_state[state_key] holds a valid canonical key, resetting otherwise."""
    current = st.session_state.get(state_key)
    if current in valid_options:
        return str(current)
    st.session_state[state_key] = default
    return default


def format_number(value: float, decimals: int = 0, lang: str = DEFAULT_LANGUAGE) -> str:
    """Format a number with locale-appropriate thousands and decimal separators."""
    resolved = resolve_language(lang)
    formatted = f"{float(value):,.{decimals}f}"
    if resolved == "tr":
        return formatted.replace(",", "_").replace(".", ",").replace("_", ".")
    return formatted


def format_tl(amount: float, lang: str = DEFAULT_LANGUAGE, decimals: int = 0) -> str:
    """Format a monetary amount strictly in Turkish Lira (TL)."""
    return f"{format_number(amount, decimals=decimals, lang=lang)} TL"


def format_approx_eur(
    amount_tl: float,
    lang: str = DEFAULT_LANGUAGE,
    decimals: int = 0,
) -> str:
    """Convert a TL amount to an approximate EUR string using APPROX_EUR_TO_TL."""
    eur_val = float(amount_tl) / APPROX_EUR_TO_TL
    return f"€{format_number(eur_val, decimals=decimals, lang=lang)}"


def format_normalized_weights_summary(
    norm_weights: Mapping[str, float],
    criteria: Sequence[str],
    lang: str = DEFAULT_LANGUAGE,
) -> str:
    """Format normalized criterion percentages cleanly without double '%' artifacts."""
    resolved = resolve_language(lang)
    parts: list[str] = []
    for crit in criteria:
        pct = format_number(float(norm_weights[crit]) * 100.0, decimals=0, lang=resolved)
        parts.append(f"%{pct}" if resolved == "tr" else f"{pct}%")
    return " · ".join(parts)


def apply_editorial_plotly_theme(
    fig: go.Figure,
    *,
    hovermode: str = "closest",
    show_xgrid: bool = False,
) -> go.Figure:
    """Apply cohesive marine editorial styling across all Plotly charts."""
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=list(EDITORIAL_CHART_PALETTE),
        font={"family": "Inter, sans-serif", "color": "#0F2942", "size": 12},
        title={
            "font": {
                "family": "Plus Jakarta Sans, Inter, sans-serif",
                "size": 15,
                "color": "#0F2942",
            },
            "x": 0.0,
            "xanchor": "left",
        },
        hovermode=hovermode,
        hoverlabel={
            "bgcolor": "#FFFFFF",
            "bordercolor": "#CBD5E1",
            "font": {"family": "Inter, sans-serif", "size": 12, "color": "#0F2942"},
        },
    )
    fig.update_xaxes(
        showgrid=show_xgrid,
        gridcolor="#F1F5F9",
        zeroline=False,
        linecolor="#E2E8F0",
        tickfont={"color": "#475569", "size": 11},
        title_font={"color": "#334155", "size": 12},
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor="#F1F5F9",
        gridwidth=1,
        zeroline=False,
        linecolor="#E2E8F0",
        tickfont={"color": "#475569", "size": 11},
        title_font={"color": "#334155", "size": 12},
    )
    return fig


def render_budget_currency_ribbon(
    budget_tl: float,
    lang: str = DEFAULT_LANGUAGE,
) -> None:
    """Render a compact single-line TL + approximate EUR equivalence ribbon under budget sliders."""
    tl_str = html.escape(format_tl(budget_tl, lang=lang))
    eur_str = html.escape(format_approx_eur(budget_tl, lang=lang))
    rate_note = html.escape(
        t("budget_fx_rate_note", lang, rate=format_number(APPROX_EUR_TO_TL, 1, lang))
    )
    st.markdown(
        (
            '<div class="budget-fx-ribbon">'
            f'<span class="budget-fx-tl">{tl_str}</span>'
            f'<span class="budget-fx-eur">≈ {eur_str}</span>'
            f'<span class="budget-fx-rate">({rate_note})</span>'
            "</div>"
        ),
        unsafe_allow_html=True,
    )


def render_csv_download_button(
    df: pd.DataFrame,
    filename: str,
    key: str,
    lang: str = DEFAULT_LANGUAGE,
) -> None:
    """Render a compact right-aligned CSV export button for tabular sub-tabs."""
    csv_bytes = df.to_csv(index=False).encode("utf-8-sig")
    _, btn_col = st.columns([4.5, 1.5])
    with btn_col:
        st.download_button(
            label=t("download_csv_btn", lang),
            data=csv_bytes,
            file_name=filename,
            mime="text/csv",
            key=key,
            width="stretch",
        )


def inject_custom_css() -> None:
    """Apply corporate typography, tactile sliders, currency ribbons, and equal KPIs."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

        /* Global body & control typography */
        html, body, [class*="css"], .stApp, p, label, span, div, button, input, select {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }
        h1, h2, h3, .topbar-title, [data-testid="stMetricValue"] {
            font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
        }

        /* Hide sidebar & collapsed toggle completely */
        section[data-testid="stSidebar"],
        [data-testid="collapsedControl"],
        [data-testid="stSidebarCollapsedControl"] {
            display: none !important;
        }

        /* Prevent Streamlit's top system header from intercepting top-right clicks */
        header[data-testid="stHeader"] {
            background: transparent !important;
            pointer-events: none !important;
        }
        header[data-testid="stHeader"] button {
            pointer-events: auto !important;
        }
        #MainMenu,
        footer,
        .stDeployButton,
        [data-testid="stAppDeployButton"] {
            visibility: hidden !important;
            display: none !important;
        }

        .block-container {
            padding-top: 2.2rem !important;
            padding-bottom: 1.5rem !important;
            max-width: 1460px;
        }

        /* Strong editorial top bar typography */
        .topbar-title {
            font-size: 2.15rem;
            font-weight: 800;
            letter-spacing: -0.03em;
            color: #0F2942;
            line-height: 1.1;
            margin: 0;
        }
        .topbar-subtitle {
            font-size: 0.95rem;
            color: #64748B;
            margin: 0.25rem 0 0 0;
            line-height: 1.35;
        }

        /* Align top-bar Methodology popover button and TR|EN pill to 38px */
        [data-testid="stPopover"] > button {
            height: 38px !important;
            min-height: 38px !important;
            padding: 0 0.9rem !important;
            border-radius: 0.5rem !important;
            border: 1px solid #CBD5E1 !important;
            background-color: #FFFFFF !important;
            color: #0F2942 !important;
            font-weight: 500 !important;
            font-size: 0.86rem !important;
        }
        [data-testid="stPopover"] > button:hover {
            border-color: #0D9488 !important;
            color: #0D9488 !important;
        }
        /* Compact TR | EN pill inside top-bar column */
        [data-testid="stColumn"] [data-testid="stSegmentedControl"] {
            min-height: 38px !important;
            display: flex;
            align-items: center;
        }
        [data-testid="stColumn"] [data-testid="stSegmentedControl"] [role="radiogroup"] {
            min-height: 38px !important;
            border-radius: 0.5rem !important;
            background-color: #E2E8F0 !important;
            padding: 2px !important;
        }
        [data-testid="stColumn"] [data-testid="stSegmentedControl"] button {
            height: 34px !important;
            min-height: 34px !important;
            font-weight: 600 !important;
            font-size: 0.82rem !important;
            border-radius: 0.4rem !important;
        }

        /* Editorial underline-tab styling for the lazy module switcher */
        div[class*="st-key-module_nav_"] [data-testid="stSegmentedControl"] {
            width: 100% !important;
            margin: 0.25rem 0 0.85rem 0 !important;
            border-bottom: 1px solid #E2E8F0 !important;
            border-radius: 0 !important;
            background: transparent !important;
        }
        div[class*="st-key-module_nav_"] [role="radiogroup"] {
            background: transparent !important;
            border: none !important;
            border-radius: 0 !important;
            padding: 0 !important;
            gap: 1.6rem !important;
            box-shadow: none !important;
        }
        div[class*="st-key-module_nav_"] button {
            height: 42px !important;
            min-height: 42px !important;
            background: transparent !important;
            border: none !important;
            border-bottom: 2.5px solid transparent !important;
            border-radius: 0 !important;
            box-shadow: none !important;
            font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
            font-size: 1.02rem !important;
            font-weight: 600 !important;
            color: #475569 !important;
            padding: 0.45rem 0.2rem !important;
            margin-bottom: -1px !important;
        }
        div[class*="st-key-module_nav_"] button:hover {
            background: transparent !important;
            color: #0D9488 !important;
        }
        div[class*="st-key-module_nav_"] button[aria-checked="true"],
        div[class*="st-key-module_nav_"] button[data-testid="stBaseButton-segmented_controlActive"],
        div[class*="st-key-module_nav_"] button[kind="segmented_controlActive"] {
            background: transparent !important;
            color: #0D9488 !important;
            border-bottom: 2.5px solid #0D9488 !important;
        }

        /* White bordered cards & single-line left-panel subheaders */
        [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #FFFFFF;
            border-color: #E2E8F0 !important;
            border-radius: 0.65rem;
        }
        [data-testid="stVerticalBlockBorderWrapper"] h3 {
            font-size: 1.22rem !important;
            line-height: 1.25 !important;
            letter-spacing: -0.015em !important;
            white-space: nowrap !important;
            margin-bottom: 0.25rem !important;
        }
        [data-testid="stVerticalBlockBorderWrapper"] [data-testid="stHeadingWithActionElements"] {
            flex-wrap: nowrap !important;
            align-items: center !important;
        }

        /* Equal-height KPI cards across all 3 tabs + zero truncation */
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) {
            align-items: stretch !important;
        }
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="stColumn"] {
            display: flex !important;
            flex-direction: column !important;
        }
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="stColumn"] > div,
        [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) [data-testid="stElementContainer"]:has([data-testid="stMetric"]) {
            height: 100% !important;
            flex: 1 1 auto !important;
        }
        [data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 0.65rem;
            padding: 0.75rem 0.95rem;
            height: 100% !important;
            min-height: 120px !important;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }
        [data-testid="stMetricLabel"] {
            color: #475569 !important;
            font-size: 0.80rem !important;
            font-weight: 500 !important;
        }
        [data-testid="stMetricLabel"] p,
        [data-testid="stMetricLabel"] div {
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: clip !important;
            line-height: 1.25 !important;
        }
        [data-testid="stMetricValue"],
        [data-testid="stMetricValue"] > div {
            color: #0F2942 !important;
            font-size: clamp(1.2rem, 1.45vw, 1.5rem) !important;
            font-weight: 700 !important;
            font-variant-numeric: tabular-nums !important;
            line-height: 1.2 !important;
            white-space: nowrap !important;
            overflow: visible !important;
            text-overflow: clip !important;
        }
        [data-testid="stMetricDelta"],
        [data-testid="stMetricDelta"] > div {
            color: #64748B !important;
            font-size: 0.76rem !important;
            line-height: 1.3 !important;
            font-variant-numeric: tabular-nums !important;
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: clip !important;
        }
        [data-testid="stMetricDelta"] svg {
            display: none !important;
        }
        [data-testid="stDataFrame"] {
            font-variant-numeric: tabular-nums !important;
        }

        /* Budget TL + EUR live equivalence ribbon */
        .budget-fx-ribbon {
            display: flex;
            flex-wrap: wrap;
            align-items: baseline;
            gap: 0.45rem;
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 0.5rem;
            padding: 0.42rem 0.72rem;
            margin-top: -0.25rem;
            margin-bottom: 0.65rem;
            font-variant-numeric: tabular-nums;
        }
        .budget-fx-tl {
            font-weight: 700;
            font-size: 0.84rem;
            color: #0F2942;
        }
        .budget-fx-eur {
            font-weight: 600;
            font-size: 0.82rem;
            color: #0F766E;
        }
        .budget-fx-rate {
            font-size: 0.75rem;
            font-style: italic;
            color: #64748B;
        }

        /* Compact AHP Consistency status strip */
        .cr-status-strip {
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-left: 4px solid #0D9488;
            border-radius: 0.5rem;
            padding: 0.55rem 0.75rem;
            margin-top: 0.35rem;
        }
        .cr-status-strip.cr-warn {
            border-left-color: #D97706;
        }
        .cr-strip-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.5rem;
            font-size: 0.83rem;
            font-weight: 600;
            color: #0F2942;
            font-variant-numeric: tabular-nums;
        }
        .cr-strip-badge {
            font-size: 0.75rem;
            font-weight: 600;
            color: #0D9488;
        }
        .cr-status-strip.cr-warn .cr-strip-badge {
            color: #B45309;
        }
        .cr-strip-sub {
            font-size: 0.76rem;
            color: #64748B;
            margin-top: 0.2rem;
            font-variant-numeric: tabular-nums;
            white-space: normal;
        }
        .cr-term {
            border-bottom: 1px dotted #94A3B8;
            cursor: help;
        }

        /* Tactile BaseWeb sliders with clean teal badge & halo */
        div[data-testid="stSlider"] {
            padding-top: 0.25rem !important;
        }
        div[data-testid="stSlider"] > label {
            margin-bottom: 0.45rem !important;
        }
        div[data-testid="stSlider"] [data-baseweb="slider"] > div > div {
            height: 6px !important;
            border-radius: 999px !important;
            background-color: #E2E8F0 !important;
        }
        div[data-testid="stSlider"] [data-baseweb="slider"] > div > div > div {
            height: 6px !important;
            border-radius: 999px !important;
            background-color: #0D9488 !important;
        }
        div[data-testid="stSlider"] [role="slider"] {
            width: 18px !important;
            height: 18px !important;
            background-color: #FFFFFF !important;
            border: 2.5px solid #0D9488 !important;
            border-radius: 50% !important;
            box-shadow: 0 1px 4px rgba(15, 41, 66, 0.20) !important;
            transition: box-shadow 0.15s ease !important;
        }
        div[data-testid="stSlider"] [role="slider"]:hover,
        div[data-testid="stSlider"] [role="slider"]:focus,
        div[data-testid="stSlider"] [role="slider"]:active {
            box-shadow: 0 0 0 4px rgba(13, 148, 136, 0.16) !important;
        }
        div[data-testid="stSliderThumbValue"] {
            background-color: #F0FDFA !important;
            color: #0F766E !important;
            border: 1px solid #CCFBF1 !important;
            border-radius: 6px !important;
            padding: 1px 6px !important;
            font-size: 0.75rem !important;
            font-weight: 600 !important;
            font-variant-numeric: tabular-nums !important;
            top: -26px !important;
        }

        /* Hierarchical tab bar: bold main tabs, compact nested card tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 1.6rem;
            border-bottom: 1px solid #E2E8F0;
        }
        .stTabs [data-baseweb="tab"] {
            font-weight: 600;
            font-size: 1.02rem;
            color: #475569;
            padding: 0.55rem 0.25rem;
        }
        [data-testid="stVerticalBlockBorderWrapper"] .stTabs [data-baseweb="tab-list"] {
            gap: 1.15rem;
        }
        [data-testid="stVerticalBlockBorderWrapper"] .stTabs [data-baseweb="tab"] {
            font-size: 0.90rem;
            padding: 0.45rem 0.2rem;
        }
        .stTabs [aria-selected="true"] {
            color: #0D9488 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_row(items: Sequence[dict[str, Any]], columns_per_row: int = 4) -> None:
    """Render equal-height bordered KPI metric cards with optional ⓘ tooltips."""
    if not items:
        return
    cols_n = max(1, min(int(columns_per_row), len(items)))
    for start in range(0, len(items), cols_n):
        chunk = items[start : start + cols_n]
        cols = st.columns(len(chunk))
        for col, item in zip(cols, chunk):
            with col:
                st.metric(
                    label=str(item["label"]),
                    value=str(item["value"]),
                    delta=item.get("delta"),
                    delta_color=item.get("delta_color", "off"),
                    delta_arrow=item.get("delta_arrow", "off"),
                    help=item.get("help"),
                    border=True,
                )


def build_unit_cost_dataframe(lang: str = DEFAULT_LANGUAGE) -> pd.DataFrame:
    """Build a localized DataFrame of unit cost assumptions in TL with approx. EUR."""
    rows: list[dict[str, Any]] = []
    for item in UNIT_COST_ASSUMPTIONS:
        rows.append(
            {
                t("methodology_col_code", lang): item.code,
                t("methodology_col_item", lang): unit_cost_label(item.code, lang),
                t("methodology_col_cost_tl", lang): format_tl(item.unit_cost_tl, lang=lang),
                t("methodology_col_approx_eur", lang): f"~{format_number(item.approx_eur, 0, lang)} €",
                t("methodology_col_notes", lang): unit_cost_notes(item.code, lang),
            }
        )
    return pd.DataFrame(rows)


def build_scientific_constants_dataframe(lang: str = DEFAULT_LANGUAGE) -> pd.DataFrame:
    """Build a localized DataFrame of key scientific calibration parameters."""
    rates = BLUE_CARBON_RATES_TCO2_PER_HA_YR
    rows = [
        {
            t("methodology_col_param", lang): t("sci_filtration_name", lang),
            t("methodology_col_value", lang): (
                f"{format_number(SCIENTIFIC_CONSTANTS.pinna_filtration_l_per_day, 0, lang)} L/d "
                f"({format_number(SCIENTIFIC_CONSTANTS.pinna_filtration_m3_per_year, 2, lang)} m³/yr)"
            ),
            t("methodology_col_desc", lang): t("sci_filtration_desc", lang),
        },
        {
            t("methodology_col_param", lang): t("sci_seagrass_depth_name", lang),
            t("methodology_col_value", lang): f"≤ {format_number(SCIENTIFIC_CONSTANTS.seagrass_max_depth_m, 1, lang)} m",
            t("methodology_col_desc", lang): t("sci_seagrass_depth_desc", lang),
        },
        {
            t("methodology_col_param", lang): t("sci_pinna_share_name", lang),
            t("methodology_col_value", lang): f"{format_number(SCIENTIFIC_CONSTANTS.target_seagrass_pinna_share * 100.0, 1, lang)}%",
            t("methodology_col_desc", lang): t("sci_pinna_share_desc", lang),
        },
        {
            t("methodology_col_param", lang): t("sci_erdek_juv_name", lang),
            t("methodology_col_value", lang): format_number(SCIENTIFIC_CONSTANTS.erdek_target_juvenile_ratio, 2, lang),
            t("methodology_col_desc", lang): t("sci_erdek_juv_desc", lang),
        },
        {
            t("methodology_col_param", lang): t("sci_blue_carbon_name", lang),
            t("methodology_col_value", lang): (
                f"{rates['posidonia_oceanica']} / {rates['mixed_seagrass']} / "
                f"{rates['cymodocea_nodosa']} / {rates['bare_sand']}"
            ),
            t("methodology_col_desc", lang): t("sci_blue_carbon_desc", lang),
        },
    ]
    return pd.DataFrame(rows)


def render_methodology_popover(
    dataset_summary: Mapping[str, int] | None = None,
    lang: str = DEFAULT_LANGUAGE,
) -> None:
    """Render the top-bar Methodology popover with scientific, synthetic, and TL cost info."""
    with st.popover(
        t("topbar_methodology_btn", lang),
        help=t("topbar_methodology_help", lang),
        width="stretch",
    ):
        st.info(f"**{t('banner_title', lang)}**\n\n{t('banner_body', lang)}")

        if dataset_summary is not None:
            st.markdown(f"**{t('topbar_dataset_header', lang)}**")
            render_kpi_row(
                [
                    {
                        "label": t("topbar_stations_count", lang),
                        "value": format_number(dataset_summary.get("stations", 0), 0, lang),
                    },
                    {
                        "label": t("topbar_candidates_count", lang),
                        "value": format_number(dataset_summary.get("candidates", 0), 0, lang),
                    },
                    {
                        "label": t("topbar_interventions_count", lang),
                        "value": format_number(dataset_summary.get("interventions", 0), 0, lang),
                    },
                    {
                        "label": t("topbar_total_pinna", lang),
                        "value": format_number(dataset_summary.get("total_pinna", 0), 0, lang),
                    },
                ],
                columns_per_row=4,
            )

        st.markdown(f"**{t('methodology_unit_cost_heading', lang)}**")
        rate_str = format_number(APPROX_EUR_TO_TL, decimals=1, lang=lang)
        st.caption(t("methodology_eur_scale_note", lang, rate=rate_str))
        st.dataframe(
            build_unit_cost_dataframe(lang),
            width="stretch",
            hide_index=True,
        )

        st.markdown(f"**{t('methodology_sci_heading', lang)}**")
        st.dataframe(
            build_scientific_constants_dataframe(lang),
            width="stretch",
            hide_index=True,
        )

        st.markdown(f"**{t('methodology_models_heading', lang)}**")
        st.markdown(t("methodology_models_body", lang))
