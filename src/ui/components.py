"""Shared corporate palettes, formatters, KPI cards, and methodology popover."""

from __future__ import annotations

from typing import Any, Mapping, Sequence

import pandas as pd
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


def inject_custom_css() -> None:
    """Apply clean zero-sidebar split-screen corporate geospatial analytics styling."""
    st.markdown(
        """
        <style>
        /* Hide sidebar & collapsed toggle completely */
        section[data-testid="stSidebar"],
        [data-testid="collapsedControl"],
        [data-testid="stSidebarCollapsedControl"] {
            display: none !important;
        }
        /* Reduce top Streamlit chrome clutter */
        #MainMenu,
        footer,
        .stDeployButton,
        [data-testid="stAppDeployButton"] {
            visibility: hidden !important;
            display: none !important;
        }
        header[data-testid="stHeader"] {
            height: 0.4rem;
            background: transparent;
        }
        .block-container {
            padding-top: 1.15rem !important;
            padding-bottom: 1.5rem !important;
            max-width: 1460px;
        }
        /* Clean typographic top bar */
        .topbar-title {
            font-size: 1.55rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: #0F2942;
            line-height: 1.2;
            margin: 0;
        }
        .topbar-subtitle {
            font-size: 0.88rem;
            color: #475569;
            margin: 0.15rem 0 0 0;
            line-height: 1.35;
        }
        /* White bordered cards and KPI metrics */
        [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #FFFFFF;
            border-color: #E2E8F0 !important;
            border-radius: 0.65rem;
        }
        [data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 0.65rem;
            padding: 0.7rem 0.9rem;
        }
        [data-testid="stMetricLabel"] {
            color: #475569 !important;
            font-size: 0.80rem !important;
        }
        [data-testid="stMetricValue"] {
            color: #0F2942 !important;
            font-size: 1.35rem !important;
            font-weight: 700 !important;
        }
        /* Crisp tab bar */
        .stTabs [data-baseweb="tab-list"] {
            gap: 1.25rem;
            border-bottom: 1px solid #E2E8F0;
        }
        .stTabs [data-baseweb="tab"] {
            font-weight: 600;
            font-size: 0.94rem;
            color: #475569;
            padding: 0.55rem 0.25rem;
        }
        .stTabs [aria-selected="true"] {
            color: #0D9488 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_row(items: Sequence[dict[str, Any]], columns_per_row: int = 4) -> None:
    """Render bordered KPI metric cards with optional ⓘ help tooltips."""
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
