"""Shared visual palettes, formatters, KPI cards, and methodology panels."""

from __future__ import annotations

from typing import Any, Sequence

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
    "critical_intervention": "#C0392B",
    "absolute_protection": "#0B6E8F",
    "high_protection": "#2E8B57",
    "restoration_priority": "#D97706",
}

SEAGRASS_COLORS: dict[str, str] = {
    "posidonia_oceanica": "#1B7F5C",
    "mixed_seagrass": "#2FA37C",
    "cymodocea_nodosa": "#76B947",
    "bare_sand": "#C8B08A",
}

INTERVENTION_TYPE_COLORS: dict[str, str] = {
    "eco_mooring": "#0B6E8F",
    "seagrass_restoration": "#2E8B57",
    "monitoring": "#6366F1",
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
    """Apply subtle marine-themed styling aligned with .streamlit/config.toml."""
    st.markdown(
        """
        <style>
        .marmara-banner {
            background: linear-gradient(135deg, #E6F4F8 0%, #F2F9FB 100%);
            border-left: 5px solid #0B6E8F;
            border-radius: 0.5rem;
            padding: 0.85rem 1.1rem;
            margin-bottom: 0.9rem;
            color: #102A43;
        }
        .marmara-banner-title {
            font-weight: 700;
            font-size: 0.98rem;
            color: #0B4F6C;
            margin-bottom: 0.25rem;
        }
        .marmara-banner-body {
            font-size: 0.88rem;
            line-height: 1.45;
            margin: 0;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 0.5rem;
        }
        .stTabs [data-baseweb="tab"] {
            font-weight: 600;
            padding: 0.45rem 0.95rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_synthetic_banner(lang: str = DEFAULT_LANGUAGE) -> None:
    """Render the transparent top disclaimer banner for synthetic calibration."""
    title = t("banner_title", lang)
    body = t("banner_body", lang)
    st.markdown(
        (
            '<div class="marmara-banner">'
            f'<div class="marmara-banner-title">ℹ️ {title}</div>'
            f'<p class="marmara-banner-body">{body}</p>'
            "</div>"
        ),
        unsafe_allow_html=True,
    )


def render_kpi_row(items: Sequence[dict[str, Any]], columns_per_row: int = 4) -> None:
    """Render bordered KPI metric cards in responsive rows."""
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


def render_methodology_expander(lang: str = DEFAULT_LANGUAGE) -> None:
    """Render the collapsible methodology, scientific parameters, and TL unit-cost box."""
    with st.expander(t("methodology_expander_title", lang), expanded=False):
        st.subheader(t("methodology_unit_cost_heading", lang))
        rate_str = format_number(APPROX_EUR_TO_TL, decimals=1, lang=lang)
        st.caption(t("methodology_eur_scale_note", lang, rate=rate_str))
        st.dataframe(
            build_unit_cost_dataframe(lang),
            width="stretch",
            hide_index=True,
        )

        st.subheader(t("methodology_sci_heading", lang))
        st.dataframe(
            build_scientific_constants_dataframe(lang),
            width="stretch",
            hide_index=True,
        )

        st.subheader(t("methodology_models_heading", lang))
        st.markdown(t("methodology_models_body", lang))
