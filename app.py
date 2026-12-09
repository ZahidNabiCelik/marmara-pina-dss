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

MODULE_KEYS: tuple[str, ...] = ("mcdm", "mooring", "portfolio")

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


def _on_module_change(widget_key: str) -> None:
    """Sync canonical active_module and prevent None when clicking the active pill."""
    selected = st.session_state.get(widget_key)
    if selected in MODULE_KEYS:
        st.session_state["active_module"] = str(selected)
    else:
        fallback = sanitize_canonical_state("active_module", MODULE_KEYS, "mcdm")
        st.session_state[widget_key] = fallback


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


def _render_module_nav(lang: str) -> str:
    """Render lazy module navigation bar returning the active canonical module key."""
    canonical_module = sanitize_canonical_state("active_module", MODULE_KEYS, "mcdm")
    nav_widget_key = f"module_nav_{lang}"
    sanitize_canonical_state(nav_widget_key, MODULE_KEYS, canonical_module)
    if st.session_state.get(nav_widget_key) != canonical_module:
        st.session_state[nav_widget_key] = canonical_module

    selected_raw = st.segmented_control(
        t("nav_module_label", lang),
        options=list(MODULE_KEYS),
        default=canonical_module,
        selection_mode="single",
        format_func=lambda code: t(f"tab_{code}", lang),
        key=nav_widget_key,
        label_visibility="collapsed",
        on_change=_on_module_change,
        args=(nav_widget_key,),
        width="content",
    )
    active_module = str(selected_raw) if selected_raw in MODULE_KEYS else canonical_module
    st.session_state["active_module"] = active_module
    return active_module


def main() -> None:
    """Run the zero-sidebar lazy-rendered 3-module Marmara Pina DSS application."""
    inject_custom_css()
    dataset = load_cached_dataset()
    lang = _render_top_bar(dataset)
    active_module = _render_module_nav(lang)

    if active_module == "mcdm":
        render_mcdm_tab(
            stations_df=dataset.stations,
            habitats=dataset.habitats,
            lang=lang,
        )
    elif active_module == "mooring":
        render_mooring_tab(
            stations_df=dataset.stations,
            candidates_df=dataset.mooring_candidates,
            habitats=dataset.habitats,
            lang=lang,
        )
    else:
        render_portfolio_tab(
            interventions_df=dataset.interventions,
            lang=lang,
        )


if __name__ == "__main__":
    main()
