"""Marmara Blue-DSS: Streamlit Decision Support System entry point."""

from __future__ import annotations

import streamlit as st

from src.data.loader import LoadedDataset, load_all_data
from src.ui.components import (
    format_number,
    inject_custom_css,
    render_methodology_expander,
    render_synthetic_banner,
)
from src.ui.i18n import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES, resolve_language, t
from src.ui.tab_mcdm import render_mcdm_tab
from src.ui.tab_mooring import render_mooring_tab
from src.ui.tab_portfolio import render_portfolio_tab

st.set_page_config(
    page_title="Marmara Blue-DSS",
    page_icon="🐚",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def load_cached_dataset() -> LoadedDataset:
    """Load and cache the validated synthetic Marmara datasets."""
    return load_all_data(auto_generate=True)


def _render_sidebar(dataset: LoadedDataset) -> str:
    """Render sidebar language selector and dataset overview, returning active lang."""
    with st.sidebar:
        st.markdown("## 🐚 Marmara Blue-DSS")
        selected_lang = st.radio(
            t("sidebar_lang_label", DEFAULT_LANGUAGE),
            options=list(SUPPORTED_LANGUAGES),
            index=0,
            horizontal=True,
            format_func=lambda code: "🇹🇷 TR" if code == "tr" else "🇬🇧 EN",
            key="app_language",
        )
        lang = resolve_language(selected_lang)
        st.caption(t("sidebar_brand_caption", lang))
        st.divider()

        st.markdown(f"**{t('sidebar_dataset_header', lang)}**")
        c1, c2 = st.columns(2)
        with c1:
            st.metric(
                t("sidebar_stations_count", lang),
                format_number(len(dataset.stations), 0, lang),
            )
            st.metric(
                t("sidebar_interventions_count", lang),
                format_number(len(dataset.interventions), 0, lang),
            )
        with c2:
            st.metric(
                t("sidebar_candidates_count", lang),
                format_number(len(dataset.mooring_candidates), 0, lang),
            )
            st.metric(
                t("sidebar_total_pinna", lang),
                format_number(int(dataset.stations["pinna_count"].sum()), 0, lang),
            )

        st.divider()
        st.markdown(f"**{t('sidebar_scope_header', lang)}**")
        st.caption(t("sidebar_scope_body", lang))
        st.markdown(f"**{t('sidebar_workflow_header', lang)}**")
        st.caption(t("sidebar_workflow_body", lang))

    return lang


def main() -> None:
    """Run the 3-module Marmara Blue-DSS Streamlit application."""
    inject_custom_css()
    dataset = load_cached_dataset()
    lang = _render_sidebar(dataset)

    st.title(f"🌊 {t('app_title', lang)}")
    st.markdown(t("app_subtitle", lang))
    render_synthetic_banner(lang)
    render_methodology_expander(lang)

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
