"""Marmara Pina DSS: Zero-Sidebar Split-Screen Geospatial Decision Support System."""

from __future__ import annotations

import streamlit as st

from src.data.loader import LoadedDataset, load_all_data
from src.ui.components import (
    inject_custom_css,
    render_methodology_popover,
    sanitize_canonical_state,
)
from src.ui.i18n import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES, resolve_language, t
from src.ui.tab_mcdm import render_mcdm_tab
from src.ui.tab_mooring import render_mooring_tab
from src.ui.tab_portfolio import render_portfolio_tab

st.set_page_config(
    page_title="Marmara Pina DSS",
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_data(show_spinner=False)
def load_cached_dataset() -> LoadedDataset:
    """Load and cache the validated synthetic Marmara datasets."""
    return load_all_data(auto_generate=True)


def _on_lang_change() -> None:
    """Sync canonical active_lang and prevent None when clicking the active pill."""
    selected = st.session_state.get("lang_selector")
    if selected in SUPPORTED_LANGUAGES:
        st.session_state["active_lang"] = str(selected)
    else:
        fallback = sanitize_canonical_state("active_lang", SUPPORTED_LANGUAGES, DEFAULT_LANGUAGE)
        st.session_state["lang_selector"] = fallback


def _render_top_bar(dataset: LoadedDataset) -> str:
    """Render the logo-less single-row top bar with Methodology popover and TR | EN pill."""
    active_lang = sanitize_canonical_state("active_lang", SUPPORTED_LANGUAGES, DEFAULT_LANGUAGE)
    dataset_summary = {
        "stations": len(dataset.stations),
        "candidates": len(dataset.mooring_candidates),
        "interventions": len(dataset.interventions),
        "total_pinna": int(dataset.stations["pinna_count"].sum()),
    }

    title_col, meth_col, lang_col = st.columns([6.6, 2.0, 1.4], vertical_alignment="center")

    with lang_col:
        selected = st.segmented_control(
            t("topbar_lang_label", active_lang),
            options=list(SUPPORTED_LANGUAGES),
            default=active_lang,
            selection_mode="single",
            format_func=lambda code: str(code).upper(),
            key="lang_selector",
            label_visibility="collapsed",
            on_change=_on_lang_change,
            width="stretch",
        )

    if selected in SUPPORTED_LANGUAGES:
        st.session_state["active_lang"] = str(selected)
    lang = resolve_language(st.session_state.get("active_lang", DEFAULT_LANGUAGE))

    with title_col:
        st.markdown(
            (
                f'<div class="topbar-title">{t("app_title", lang)}</div>'
                f'<p class="topbar-subtitle">{t("app_subtitle", lang)}</p>'
            ),
            unsafe_allow_html=True,
        )

    with meth_col:
        render_methodology_popover(dataset_summary=dataset_summary, lang=lang)

    return lang


def main() -> None:
    """Run the zero-sidebar 3-module Marmara Pina DSS Streamlit application."""
    inject_custom_css()
    dataset = load_cached_dataset()
    lang = _render_top_bar(dataset)

    tab1, tab2, tab3 = st.tabs(
        [
            t("tab_mcdm", lang),
            t("tab_mooring", lang),
            t("tab_portfolio", lang),
        ]
    )

    with tab1:
        mcdm_result = render_mcdm_tab(
            stations_df=dataset.stations,
            habitats=dataset.habitats,
            lang=lang,
        )

    with tab2:
        render_mooring_tab(
            scored_stations_df=mcdm_result.scored_stations,
            candidates_df=dataset.mooring_candidates,
            habitats=dataset.habitats,
            lang=lang,
        )

    with tab3:
        render_portfolio_tab(
            interventions_df=dataset.interventions,
            lang=lang,
        )


if __name__ == "__main__":
    main()
