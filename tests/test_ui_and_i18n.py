"""Tests for centralized i18n parity, UI builders, zero-sidebar layout, and AppTest."""

from __future__ import annotations

import warnings
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.config import (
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
    build_scientific_constants_dataframe,
    build_unit_cost_dataframe,
    format_number,
    format_tl,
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
        for key, value in TRANSLATIONS[lang].items():
            assert isinstance(value, str) and value.strip(), f"Empty translation for {lang}.{key}"

    assert t("app_title", "unknown_lang") == TRANSLATIONS["tr"]["app_title"]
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
    """Currency/number formatting and methodology tables respect TR/EN and TL rules."""
    assert format_tl(1_250_000, "tr") == "1.250.000 TL"
    assert format_tl(1_250_000, "en") == "1,250,000 TL"
    assert format_number(54.75, decimals=2, lang="tr") == "54,75"
    assert format_number(54.75, decimals=2, lang="en") == "54.75"

    for lang in SUPPORTED_LANGUAGES:
        unit_df = build_unit_cost_dataframe(lang)
        sci_df = build_scientific_constants_dataframe(lang)
        assert len(unit_df) == len(UNIT_COST_ASSUMPTIONS)
        assert len(sci_df) == 5


def test_zero_sidebar_architecture_in_ui_sources() -> None:
    """Ensure st.sidebar is never used in app.py or src/ui/*.py."""
    ui_files = [PROJECT_ROOT / "app.py", *(PROJECT_ROOT / "src" / "ui").glob("*.py")]
    for path in ui_files:
        text = path.read_text(encoding="utf-8")
        assert "st.sidebar" not in text, f"Forbidden st.sidebar reference found in {path}"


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
            html_1 = m1.get_root().render()
            assert "leaflet" in html_1.lower()

            m2 = build_mooring_map(mooring_res, ds.habitats, ds.mooring_candidates, lang=lang)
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

    sel_res = solve_portfolio_weighted(ds.interventions, budget_tl=8_000_000.0, lambda_pinna=0.65)
    pareto_res = compute_pareto_frontier(ds.interventions, budget_tl=8_000_000.0, n_points=10)
    curve_df = compute_budget_impact_curve(ds.interventions, lambda_pinna=0.65, n_steps=6)

    fig_pareto = build_pareto_figure(pareto_res, sel_res, lang="tr")
    assert len(fig_pareto.data) == 2
    frontier_trace = fig_pareto.data[0]
    selected_trace = fig_pareto.data[1]

    hover_tpl = str(frontier_trace.hovertemplate or "").lower()
    assert "lambda" not in hover_tpl
    assert "λ" not in hover_tpl
    assert selected_trace.x[0] == pytest.approx(sel_res.total_blue_carbon_tco2_yr)
    assert selected_trace.y[0] == sel_res.total_protected_pinna

    fig_curve = build_budget_impact_figure(curve_df, 8_000_000.0, lang="en")
    assert len(fig_curve.data) == 2

    fig_type, fig_reg = build_cost_breakdown_figures(sel_res, lang="tr")
    assert len(fig_type.data) == 1
    assert len(fig_reg.data) == 1


def test_streamlit_apptest_smoke_tr_and_en_switch() -> None:
    """Zero-sidebar AppTest runs cleanly in default TR and switches via top-bar lang_selector."""
    app_path = PROJECT_ROOT / "app.py"
    at = AppTest.from_file(app_path, default_timeout=45)
    at.run()
    assert not at.exception, f"AppTest failed in default TR mode: {at.exception}"

    assert len(at.sidebar) == 0, "Expected zero sidebar elements in zero-sidebar layout."
    assert at.selectbox(key="lang_selector").value == "tr"
    tr_tab_labels = {tab.label for tab in at.tabs}
    assert {
        "Koruma Önceliği",
        "Mapa-Şamandıra Yerleşimi",
        "Restorasyon Portföyü",
    }.issubset(tr_tab_labels)

    # Switch top-bar language selector to English and re-run
    at.selectbox(key="lang_selector").set_value("en").run()
    assert not at.exception, f"AppTest failed after switching to EN: {at.exception}"
    assert len(at.sidebar) == 0
    en_tab_labels = {tab.label for tab in at.tabs}
    assert {
        "Conservation Priority",
        "Eco-Mooring Placement",
        "Restoration Portfolio",
    }.issubset(en_tab_labels)
