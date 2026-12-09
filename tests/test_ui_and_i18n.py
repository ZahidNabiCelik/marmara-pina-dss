"""Tests for centralized i18n parity, branding, canonical state, maps, and AppTest."""

from __future__ import annotations

import warnings
from pathlib import Path

import folium
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src.config import (
    APPROX_EUR_TO_TL,
    UNIT_COST_ASSUMPTIONS,
    VALID_INTERVENTION_TYPES,
    VALID_REGIONS,
    VALID_RISK_LEVELS,
    VALID_SCALE_TIERS,
    VALID_SEAGRASS_TYPES,
)
from src.data.loader import load_all_data
from src.models.eco_mooring import VALID_WEIGHT_MODES, solve_eco_mooring_mclp
from src.models.mcdm import (
    AHP_PRESETS,
    CONSERVATION_CLASSES,
    CRITERIA_ORDER,
    run_mcdm_analysis,
    run_weight_sensitivity,
)
from src.models.portfolio import (
    compute_budget_impact_curve,
    compute_pareto_frontier,
    solve_portfolio_weighted,
)
from src.ui.components import (
    EDITORIAL_CHART_PALETTE,
    build_scientific_constants_dataframe,
    build_unit_cost_dataframe,
    format_approx_eur,
    format_normalized_weights_summary,
    format_number,
    format_tl,
    sanitize_canonical_state,
)
from src.ui.i18n import (
    DEFAULT_LANGUAGE,
    SUPPORTED_LANGUAGES,
    TRANSLATIONS,
    ahp_preset_label,
    conservation_class_label,
    criterion_help,
    criterion_label,
    intervention_type_label,
    region_label,
    risk_level_label,
    scale_tier_label,
    seagrass_label,
    t,
    unit_cost_label,
    unit_cost_notes,
    weight_mode_label,
)
from src.ui.maps import build_mcdm_map, build_mooring_map
from src.ui.tab_mcdm import build_quadrant_scatter_figure, build_sensitivity_figure
from src.ui.tab_portfolio import (
    build_budget_impact_figure,
    build_cost_breakdown_figures,
    build_pareto_figure,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_i18n_tr_en_key_parity_and_non_empty() -> None:
    """TR and EN dictionaries contain identical, non-empty keys and default is 'tr'."""
    assert DEFAULT_LANGUAGE == "tr"
    assert SUPPORTED_LANGUAGES == ("tr", "en")

    tr_keys = set(TRANSLATIONS["tr"].keys())
    en_keys = set(TRANSLATIONS["en"].keys())
    assert tr_keys == en_keys, f"Mismatched i18n keys: tr-en={tr_keys - en_keys}, en-tr={en_keys - tr_keys}"

    for lang in SUPPORTED_LANGUAGES:
        assert TRANSLATIONS[lang]["app_title"] == "Marmara Pina DSS"
        for key, value in TRANSLATIONS[lang].items():
            assert isinstance(value, str) and value.strip(), f"Empty translation for {lang}.{key}"

    assert t("app_title", "unknown_lang") == "Marmara Pina DSS"
    with pytest.raises(KeyError):
        t("non_existent_translation_key", "tr")


def test_i18n_domain_helpers_cover_all_enums() -> None:
    """All domain enum codes translate cleanly in both TR and EN."""
    for lang in SUPPORTED_LANGUAGES:
        for reg in VALID_REGIONS:
            assert region_label(reg, lang)
        for cls_code in CONSERVATION_CLASSES:
            assert conservation_class_label(cls_code, lang)
        for sg in VALID_SEAGRASS_TYPES:
            assert seagrass_label(sg, lang)
        for risk in VALID_RISK_LEVELS:
            assert risk_level_label(risk, lang)
        for itype in VALID_INTERVENTION_TYPES:
            assert intervention_type_label(itype, lang)
        for tier in VALID_SCALE_TIERS:
            assert scale_tier_label(tier, lang)
        for crit in CRITERIA_ORDER:
            assert criterion_label(crit, lang)
            assert criterion_help(crit, lang)
        for preset in (*AHP_PRESETS.keys(), "custom"):
            assert ahp_preset_label(preset, lang)
        for mode in VALID_WEIGHT_MODES:
            assert weight_mode_label(mode, lang)
        for item in UNIT_COST_ASSUMPTIONS:
            assert unit_cost_label(item.code, lang)
            assert unit_cost_notes(item.code, lang)


def test_formatters_and_methodology_tables() -> None:
    """Currency/number formatting, normalized summary, and methodology tables are clean."""
    assert format_tl(1_250_000, "tr") == "1.250.000 TL"
    assert format_tl(1_250_000, "en") == "1,250,000 TL"
    expected_eur = round(3_000_000.0 / APPROX_EUR_TO_TL)
    assert format_approx_eur(3_000_000.0, "tr") == f"€{expected_eur:,}".replace(",", ".")
    assert format_approx_eur(3_000_000.0, "en") == f"€{expected_eur:,}"
    assert format_number(54.75, decimals=2, lang="tr") == "54,75"
    assert format_number(54.75, decimals=2, lang="en") == "54.75"

    weights = {
        "habitat_area_continuity": 0.34,
        "juvenile_ratio": 0.20,
        "blue_carbon": 0.17,
        "anchoring_pressure": 0.29,
    }
    tr_summary = format_normalized_weights_summary(weights, CRITERIA_ORDER, "tr")
    en_summary = format_normalized_weights_summary(weights, CRITERIA_ORDER, "en")
    assert tr_summary == "%34 · %20 · %17 · %29"
    assert en_summary == "34% · 20% · 17% · 29%"
    assert "%%" not in t("mcdm_norm_weight", "en", summary=en_summary)
    assert "%" not in t("mcdm_norm_weight", "tr", summary=tr_summary).replace(tr_summary, "")

    for lang in SUPPORTED_LANGUAGES:
        unit_df = build_unit_cost_dataframe(lang)
        sci_df = build_scientific_constants_dataframe(lang)
        assert len(unit_df) == len(UNIT_COST_ASSUMPTIONS)
        assert len(sci_df) == 5


def test_zero_sidebar_and_branding_in_ui_sources() -> None:
    """Ensure st.sidebar and legacy Marmara Blue-DSS strings do not exist in UI sources."""
    ui_files = [PROJECT_ROOT / "app.py", *(PROJECT_ROOT / "src" / "ui").glob("*.py")]
    for path in ui_files:
        text = path.read_text(encoding="utf-8")
        assert "st.sidebar" not in text, f"Forbidden st.sidebar reference found in {path}"
        assert "Marmara Blue-DSS" not in text, f"Legacy branding found in {path}"


def test_sanitize_canonical_state_resets_translated_values() -> None:
    """Invalid or translated values in session_state reset cleanly to canonical defaults."""
    key = "_test_canonical_key"
    st.session_state[key] = "Dengeli Koruma"
    resolved = sanitize_canonical_state(key, list(AHP_PRESETS.keys()), "balanced")
    assert resolved == "balanced"
    assert st.session_state[key] == "balanced"
    del st.session_state[key]


def test_folium_maps_render_without_warnings() -> None:
    """Module 1 and Module 2 Folium maps render cleanly in TR and EN without warnings."""
    ds = load_all_data(auto_generate=False)
    mcdm_res = run_mcdm_analysis(ds.stations)
    mooring_res = solve_eco_mooring_mclp(mcdm_res.scored_stations, ds.mooring_candidates)
    zero_mooring_res = solve_eco_mooring_mclp(
        mcdm_res.scored_stations,
        ds.mooring_candidates,
        budget_tl=0.0,
    )

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        for lang in SUPPORTED_LANGUAGES:
            m1 = build_mcdm_map(mcdm_res.scored_stations, ds.habitats, lang=lang)
            m1_tiles = [c for c in m1._children.values() if isinstance(c, folium.TileLayer)]
            assert [tl.layer_name for tl in m1_tiles if tl.show] == ["OpenStreetMap"]
            assert {tl.layer_name for tl in m1_tiles if not tl.show} == {"Esri Satellite"}
            assert all("carto" not in tl.layer_name.lower() for tl in m1_tiles)
            html_1 = m1.get_root().render()
            assert "leaflet" in html_1.lower()

            m2 = build_mooring_map(mooring_res, ds.habitats, ds.mooring_candidates, lang=lang)
            m2_tiles = [c for c in m2._children.values() if isinstance(c, folium.TileLayer)]
            assert [tl.layer_name for tl in m2_tiles if tl.show] == ["OpenStreetMap"]
            assert {tl.layer_name for tl in m2_tiles if not tl.show} == {"Esri Satellite"}
            assert all("carto" not in tl.layer_name.lower() for tl in m2_tiles)
            html_2 = m2.get_root().render()
            assert "leaflet" in html_2.lower()

            m2_zero = build_mooring_map(zero_mooring_res, ds.habitats, ds.mooring_candidates, lang=lang)
            assert "leaflet" in m2_zero.get_root().render().lower()

    folium_warnings = [w for w in caught if "CartoDB" in str(w.message)]
    assert not folium_warnings, f"Unexpected CartoDB warning: {folium_warnings}"


def test_plotly_builders_and_pareto_hover_no_placeholder_lambda() -> None:
    """Plotly figures render cleanly and Pareto frontier hover omits placeholder lambda_pinna."""
    ds = load_all_data(auto_generate=False)
    mcdm_res = run_mcdm_analysis(ds.stations)
    fig_quad = build_quadrant_scatter_figure(mcdm_res, lang="tr")
    assert len(fig_quad.data) >= 1

    sens_df = run_weight_sensitivity(ds.stations, target_criterion="anchoring_pressure")
    fig_sens = build_sensitivity_figure(
        sens_df,
        target_criterion="anchoring_pressure",
        current_weight=0.25,
        lang="en",
    )
    assert len(fig_sens.data) == 8
    assert fig_sens.layout.hovermode == "x unified"
    assert fig_sens.layout.paper_bgcolor == "rgba(0,0,0,0)"
    assert fig_sens.data[0].line.shape == "spline"
    assert fig_sens.data[0].line.color == EDITORIAL_CHART_PALETTE[0]

    sel_res = solve_portfolio_weighted(ds.interventions, budget_tl=8_000_000.0, lambda_pinna=0.65)
    pareto_res = compute_pareto_frontier(ds.interventions, budget_tl=8_000_000.0, n_points=10)
    curve_df = compute_budget_impact_curve(ds.interventions, lambda_pinna=0.65, n_steps=6)

    fig_pareto = build_pareto_figure(pareto_res, sel_res, lang="tr")
    assert len(fig_pareto.data) == 2
    assert fig_pareto.layout.paper_bgcolor == "rgba(0,0,0,0)"
    frontier_trace = fig_pareto.data[0]
    selected_trace = fig_pareto.data[1]

    hover_tpl = str(frontier_trace.hovertemplate or "").lower()
    assert "lambda" not in hover_tpl
    assert "λ" not in hover_tpl
    assert selected_trace.x[0] == pytest.approx(sel_res.total_blue_carbon_tco2_yr)
    assert selected_trace.y[0] == sel_res.total_protected_pinna

    fig_curve = build_budget_impact_figure(curve_df, 8_000_000.0, lang="en")
    assert len(fig_curve.data) == 2
    assert fig_curve.layout.hovermode == "x unified"
    assert fig_curve.data[0].line.shape == "spline"

    fig_type, fig_reg = build_cost_breakdown_figures(sel_res, lang="tr")
    assert len(fig_type.data) == 1
    assert len(fig_reg.data) == 1


def test_streamlit_apptest_lang_switch_and_cross_tab_regressions() -> None:
    """Verify lazy module execution, TR/EN pill switching, None-guard, and cross-module flow."""
    app_path = PROJECT_ROOT / "app.py"
    at = AppTest.from_file(app_path, default_timeout=45)
    at.run()
    assert not at.exception, f"AppTest failed in default TR mode: {at.exception}"

    assert len(at.sidebar) == 0
    assert at.segmented_control(key="lang_selector").value == "tr"
    assert at.session_state["active_module"] == "mcdm"
    assert at.segmented_control(key="module_nav_tr").value == "mcdm"
    # Lazy execution: only Module 1 sub-tabs exist on initial load
    assert {
        "Mekânsal Harita",
        "4-Kadran Analizi",
        "Ağırlık Duyarlılığı",
        "Sıralama Tablosu (32)",
    }.issubset({tab.label for tab in at.tabs})
    assert "Pareto Sınırı" not in {tab.label for tab in at.tabs}

    # Re-clicking active module preserves 'mcdm'
    at.segmented_control(key="module_nav_tr").set_value(None).run()
    assert not at.exception
    assert at.session_state["active_module"] == "mcdm"

    # 1. Switch TR -> EN via pill and verify re-clicking active pill (None) preserves 'en'
    at.segmented_control(key="lang_selector").set_value("en").run()
    assert not at.exception, f"Failed switching TR -> EN: {at.exception}"
    assert {"Spatial Map", "Ranking Table (32)"}.issubset({tab.label for tab in at.tabs})

    at.segmented_control(key="lang_selector").set_value(None).run()
    assert not at.exception, f"Active language pill click returned None error: {at.exception}"
    assert at.session_state["active_lang"] == "en"
    assert at.segmented_control(key="lang_selector").value == "en"

    # 2. Module 1 in EN: change AHP scenario & sensitivity criterion
    at.selectbox(key="mcdm_preset_en").set_value("urgent_threat").run()
    assert not at.exception, f"Failed AHP preset change in EN: {at.exception}"
    assert at.session_state["mcdm_preset_code"] == "urgent_threat"

    at.segmented_control(key="mcdm_sensitivity_target_en").set_value("anchoring_pressure").run()
    assert not at.exception, f"Failed sensitivity criterion change in EN: {at.exception}"
    assert at.session_state["mcdm_sensitivity_criterion_code"] == "anchoring_pressure"

    # 3. Switch lazily to Module 2 in EN and test mcdm_priority + pinna_count modes
    at.segmented_control(key="module_nav_en").set_value("mooring").run()
    assert not at.exception, f"Failed switching to Module 2 in EN: {at.exception}"
    assert at.session_state["active_module"] == "mooring"
    assert "Placement Map" in {tab.label for tab in at.tabs}

    at.selectbox(key="mooring_weight_mode_en").set_value("mcdm_priority").run()
    assert not at.exception, f"Failed Demand Weight Mode (mcdm_priority) in EN: {at.exception}"
    assert at.session_state["mooring_weight_mode_code"] == "mcdm_priority"

    at.selectbox(key="mooring_weight_mode_en").set_value("pinna_count").run()
    assert not at.exception, f"Failed switching Demand Weight Mode to pinna_count: {at.exception}"
    assert at.session_state["mooring_weight_mode_code"] == "pinna_count"

    # 4. Switch lazily to Module 3 in EN and toggle constraints
    at.segmented_control(key="module_nav_en").set_value("portfolio").run()
    assert not at.exception, f"Failed switching to Module 3 in EN: {at.exception}"
    assert at.session_state["active_module"] == "portfolio"
    assert {"Pareto Frontier", "Budget Sensitivity", "Cost Breakdown"}.issubset(
        {tab.label for tab in at.tabs}
    )

    at.toggle(key="portfolio_enforce_prereq").set_value(False).run()
    assert not at.exception, f"Failed toggling Prerequisites in EN: {at.exception}"

    at.toggle(key="portfolio_enforce_excl").set_value(False).run()
    assert not at.exception, f"Failed toggling Region-Type Exclusivity in EN: {at.exception}"

    # 5. Switch EN -> TR on Module 3 and verify canonical state survives cleanly without KeyError
    at.segmented_control(key="lang_selector").set_value("tr").run()
    assert not at.exception, f"Failed switching EN -> TR on Module 3: {at.exception}"
    assert at.session_state["active_module"] == "portfolio"
    assert "Pareto Sınırı" in {tab.label for tab in at.tabs}
    assert at.session_state["mcdm_preset_code"] == "urgent_threat"
    assert at.session_state["mcdm_sensitivity_criterion_code"] == "anchoring_pressure"
    assert at.session_state["mooring_weight_mode_code"] == "pinna_count"
