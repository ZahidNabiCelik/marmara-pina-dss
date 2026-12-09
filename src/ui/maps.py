"""Folium spatial map builders and rerun-safe Streamlit renderer."""

from __future__ import annotations

import html
from typing import Any

import folium
import pandas as pd
from branca.element import Element
from streamlit_folium import st_folium

from src.models.eco_mooring import EcoMooringResult
from src.models.mcdm import CONSERVATION_CLASSES
from src.ui.components import (
    CONSERVATION_CLASS_COLORS,
    SEAGRASS_COLORS,
    format_number,
    format_tl,
)
from src.ui.i18n import (
    DEFAULT_LANGUAGE,
    conservation_class_label,
    region_label,
    risk_level_label,
    seagrass_label,
    t,
)

MARMARA_CENTER: tuple[float, float] = (40.58, 28.05)
MARMARA_DEFAULT_ZOOM: int = 9


def _create_base_map(
    center: tuple[float, float] = MARMARA_CENTER,
    zoom_start: int = MARMARA_DEFAULT_ZOOM,
) -> folium.Map:
    """Create a Sea of Marmara base map with warning-free open tile layers."""
    fmap = folium.Map(
        location=[center[0], center[1]],
        zoom_start=zoom_start,
        tiles=None,
        control_scale=True,
    )
    folium.TileLayer(
        tiles="OpenStreetMap",
        name="OpenStreetMap",
        control=True,
    ).add_to(fmap)
    folium.TileLayer(
        tiles="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
        attr="&copy; OpenStreetMap contributors &copy; CARTO",
        name="Carto Light",
        control=True,
    ).add_to(fmap)
    folium.TileLayer(
        tiles=(
            "https://server.arcgisonline.com/ArcGIS/rest/services/"
            "World_Imagery/MapServer/tile/{z}/{y}/{x}"
        ),
        attr="Tiles &copy; Esri",
        name="Esri Satellite",
        control=True,
    ).add_to(fmap)
    return fmap


def _add_habitat_layer(
    fmap: folium.Map,
    habitats: dict[str, Any],
    lang: str,
    fill_opacity: float = 0.42,
) -> None:
    """Add habitat polygons colored by dominant seagrass species."""
    layer = folium.FeatureGroup(name=t("map_layer_habitats", lang), show=True)
    for feat in habitats.get("features", []):
        props = feat.get("properties", {})
        species = str(props.get("species", "bare_sand"))
        color = SEAGRASS_COLORS.get(species, "#64748B")
        hab_id = html.escape(str(props.get("habitat_id", "")))
        station_id = html.escape(str(props.get("station_id", "")))
        reg_lbl = html.escape(region_label(str(props.get("region", "erdek_bay")), lang))
        species_lbl = html.escape(seagrass_label(species, lang))
        area_str = format_number(float(props.get("area_m2", 0.0)), 0, lang)
        risk_lbl = html.escape(
            risk_level_label(str(props.get("anchoring_risk_level", "low")), lang)
        )

        tooltip_html = (
            f"<b>{hab_id}</b> ({station_id})<br>"
            f"{t('col_region', lang)}: {reg_lbl}<br>"
            f"{t('col_seagrass', lang)}: {species_lbl}<br>"
            f"{t('col_seagrass_area', lang)}: {area_str} m²<br>"
            f"{t('map_risk_level', lang)}: {risk_lbl}"
        )

        folium.GeoJson(
            data=feat,
            style_function=lambda _f, c=color, fo=fill_opacity: {
                "fillColor": c,
                "color": c,
                "weight": 1.5,
                "fillOpacity": fo,
            },
            tooltip=folium.Tooltip(tooltip_html, sticky=True),
        ).add_to(layer)

    layer.add_to(fmap)


def _add_legend_box(fmap: folium.Map, title: str, entries: list[tuple[str, str]]) -> None:
    """Attach a compact floating HTML legend to the bottom-left corner of a Folium map."""
    rows_html = "".join(
        (
            '<div style="display:flex;align-items:center;gap:6px;margin:3px 0;">'
            f'<span style="width:11px;height:11px;border-radius:50%;background:{color};'
            'display:inline-block;border:1px solid #334155;"></span>'
            f'<span>{html.escape(label)}</span>'
            "</div>"
        )
        for color, label in entries
    )
    legend_html = (
        '<div style="position:fixed;bottom:22px;left:22px;z-index:9999;'
        "background:rgba(255,255,255,0.94);padding:8px 11px;border-radius:8px;"
        'border:1px solid #CBD5E1;box-shadow:0 2px 6px rgba(15,23,42,0.15);'
        'font-family:sans-serif;font-size:12px;color:#0F172A;max-width:230px;">'
        f'<div style="font-weight:700;margin-bottom:4px;">{html.escape(title)}</div>'
        f"{rows_html}</div>"
    )
    fmap.get_root().html.add_child(Element(legend_html))


def build_mcdm_map(
    scored_stations: pd.DataFrame,
    habitats: dict[str, Any],
    lang: str = DEFAULT_LANGUAGE,
) -> folium.Map:
    """Build the Module 1 Folium map with habitat polygons and 4-class stations."""
    fmap = _create_base_map()
    _add_habitat_layer(fmap, habitats=habitats, lang=lang, fill_opacity=0.40)

    stations_layer = folium.FeatureGroup(name=t("map_layer_stations_class", lang), show=True)
    for _, row in scored_stations.iterrows():
        cls_code = str(row["conservation_class"])
        color = CONSERVATION_CLASS_COLORS.get(cls_code, "#0B6E8F")
        pinna = int(row["pinna_count"])
        radius = max(6.0, min(14.0, 5.5 + (pinna / 25.0)))

        station_name = html.escape(str(row["station_name"]))
        station_id = html.escape(str(row["station_id"]))
        reg_lbl = html.escape(region_label(str(row["region"]), lang))
        cls_lbl = html.escape(conservation_class_label(cls_code, lang))
        sg_lbl = html.escape(seagrass_label(str(row["dominant_seagrass"]), lang))
        rank_val = int(row["rank"])

        popup_html = (
            f"<div style='font-family:sans-serif;font-size:12px;min-width:210px;'>"
            f"<b>#{rank_val} · {station_id} — {station_name}</b><br>"
            f"<b>{t('col_conservation_class', lang)}:</b> {cls_lbl}<br>"
            f"<b>{t('col_region', lang)}:</b> {reg_lbl}<br>"
            f"<b>{t('col_seagrass', lang)}:</b> {sg_lbl}<br>"
            f"<b>{t('col_priority_score', lang)}:</b> {format_number(float(row['priority_score']), 3, lang)}<br>"
            f"<b>{t('col_eco_score', lang)}:</b> {format_number(float(row['ecological_value_score']), 3, lang)} | "
            f"<b>{t('col_pressure_score', lang)}:</b> {format_number(float(row['pressure_score']), 3, lang)}<br>"
            f"<b>{t('col_pinna_count', lang)}:</b> {pinna} | "
            f"<b>{t('col_juvenile_ratio', lang)}:</b> {format_number(float(row['juvenile_ratio']), 2, lang)}<br>"
            f"<b>{t('col_blue_carbon', lang)}:</b> {format_number(float(row['blue_carbon_tco2_yr']), 2, lang)}"
            f"</div>"
        )
        tooltip_txt = f"#{rank_val} {station_id}: {station_name} ({cls_lbl})"

        folium.CircleMarker(
            location=[float(row["latitude"]), float(row["longitude"])],
            radius=radius,
            color="#FFFFFF",
            weight=1.5,
            fill=True,
            fill_color=color,
            fill_opacity=0.92,
            popup=folium.Popup(popup_html, max_width=290),
            tooltip=tooltip_txt,
        ).add_to(stations_layer)

    stations_layer.add_to(fmap)
    legend_entries = [
        (CONSERVATION_CLASS_COLORS[cls_code], conservation_class_label(cls_code, lang))
        for cls_code in CONSERVATION_CLASSES
    ]
    _add_legend_box(fmap, t("map_legend_mcdm_title", lang), legend_entries)
    folium.LayerControl(collapsed=True).add_to(fmap)
    return fmap


def build_mooring_map(
    result: EcoMooringResult,
    habitats: dict[str, Any],
    all_candidates: pd.DataFrame,
    lang: str = DEFAULT_LANGUAGE,
) -> folium.Map:
    """Build the Module 2 Folium map with selected buoys, R_coverage circles, and stations."""
    fmap = _create_base_map()
    _add_habitat_layer(fmap, habitats=habitats, lang=lang, fill_opacity=0.22)

    radius_m = float(result.parameters.get("coverage_radius_m", 250.0))
    selected_ids = set(result.selected_candidates["candidate_id"].astype(str)) if not result.selected_candidates.empty else set()

    circles_layer = folium.FeatureGroup(name=t("map_layer_coverage_circles", lang), show=True)
    buoys_layer = folium.FeatureGroup(name=t("map_layer_selected_buoys", lang), show=True)

    for _, row in result.selected_candidates.iterrows():
        lat = float(row["latitude"])
        lon = float(row["longitude"])
        cid = html.escape(str(row["candidate_id"]))
        reg_lbl = html.escape(region_label(str(row["region"]), lang))
        covered_list = row.get("covered_station_ids", [])
        covered_txt = ", ".join(covered_list) if covered_list else t("none_label", lang)

        folium.Circle(
            location=[lat, lon],
            radius=radius_m,
            color="#0B6E8F",
            weight=1.8,
            fill=True,
            fill_color="#38BDF8",
            fill_opacity=0.20,
            tooltip=f"{cid} · R = {format_number(radius_m, 0, lang)} m",
        ).add_to(circles_layer)

        buoy_popup = (
            f"<div style='font-family:sans-serif;font-size:12px;min-width:210px;'>"
            f"<b>⚓ {cid}</b><br>"
            f"<b>{t('col_region', lang)}:</b> {reg_lbl}<br>"
            f"<b>{t('col_nearest_station', lang)}:</b> {html.escape(str(row['nearest_station_id']))}<br>"
            f"<b>{t('col_depth_m', lang)}:</b> {format_number(float(row['depth_m']), 1, lang)} m<br>"
            f"<b>{t('col_install_cost_tl', lang)}:</b> {format_tl(float(row['install_cost_tl']), lang)}<br>"
            f"<b>{t('col_boat_capacity', lang)}:</b> {int(row['boat_capacity'])}<br>"
            f"<b>{t('col_covered_ids', lang)}:</b> {html.escape(covered_txt)}"
            f"</div>"
        )
        folium.Marker(
            location=[lat, lon],
            icon=folium.Icon(color="darkblue", icon="anchor", prefix="fa"),
            popup=folium.Popup(buoy_popup, max_width=280),
            tooltip=f"⚓ {cid} ({reg_lbl})",
        ).add_to(buoys_layer)

    circles_layer.add_to(fmap)
    buoys_layer.add_to(fmap)

    stations_layer = folium.FeatureGroup(name=t("map_layer_stations_coverage", lang), show=True)
    for _, row in result.station_coverage.iterrows():
        is_cov = bool(row["is_covered"])
        color = "#16A34A" if is_cov else "#DC2626"
        status_lbl = t("map_status_covered", lang) if is_cov else t("map_status_uncovered", lang)
        sid = html.escape(str(row["station_id"]))
        sname = html.escape(str(row["station_name"]))
        reg_lbl = html.escape(region_label(str(row["region"]), lang))
        buoy_list = row.get("covering_candidate_ids", [])
        buoys_txt = ", ".join(buoy_list) if buoy_list else t("none_label", lang)

        st_popup = (
            f"<div style='font-family:sans-serif;font-size:12px;min-width:210px;'>"
            f"<b>{sid} — {sname}</b><br>"
            f"<b>{t('col_is_covered', lang)}:</b> {status_lbl}<br>"
            f"<b>{t('col_region', lang)}:</b> {reg_lbl}<br>"
            f"<b>{t('col_pinna_count', lang)}:</b> {int(row['pinna_count'])}<br>"
            f"<b>{t('col_prevented_loss', lang)}:</b> {format_number(float(row['prevented_annual_pinna_loss']), 2, lang)}<br>"
            f"<b>{t('col_saved_filtration', lang)}:</b> {format_number(float(row['saved_filtration_m3_yr']), 1, lang)} m³/yr<br>"
            f"<b>{t('col_covering_buoys', lang)}:</b> {html.escape(buoys_txt)}"
            f"</div>"
        )

        folium.CircleMarker(
            location=[float(row["latitude"]), float(row["longitude"])],
            radius=7.5 if is_cov else 6.0,
            color="#FFFFFF",
            weight=1.5,
            fill=True,
            fill_color=color,
            fill_opacity=0.92,
            popup=folium.Popup(st_popup, max_width=280),
            tooltip=f"{sid}: {sname} ({status_lbl})",
        ).add_to(stations_layer)

    stations_layer.add_to(fmap)

    unselected_layer = folium.FeatureGroup(
        name=t("map_layer_unselected_candidates", lang),
        show=False,
    )
    unselected_df = all_candidates.loc[
        ~all_candidates["candidate_id"].astype(str).isin(selected_ids)
    ]
    for _, row in unselected_df.iterrows():
        cid = str(row["candidate_id"])
        folium.CircleMarker(
            location=[float(row["latitude"]), float(row["longitude"])],
            radius=3.5,
            color="#64748B",
            weight=1.0,
            fill=True,
            fill_color="#94A3B8",
            fill_opacity=0.65,
            tooltip=f"{cid} · {format_tl(float(row['install_cost_tl']), lang)}",
        ).add_to(unselected_layer)
    unselected_layer.add_to(fmap)

    legend_entries = [
        ("#0B6E8F", t("map_legend_selected_buoy", lang)),
        ("#38BDF8", t("map_legend_coverage_zone", lang)),
        ("#16A34A", t("map_legend_covered_station", lang)),
        ("#DC2626", t("map_legend_uncovered_station", lang)),
    ]
    _add_legend_box(fmap, t("map_legend_mooring_title", lang), legend_entries)
    folium.LayerControl(collapsed=True).add_to(fmap)
    return fmap


def render_folium_map(fmap: folium.Map, key: str, height: int = 510) -> None:
    """Render a Folium map in Streamlit without triggering rerun feedback loops."""
    st_folium(
        fmap,
        height=height,
        use_container_width=True,
        returned_objects=[],
        key=key,
    )
