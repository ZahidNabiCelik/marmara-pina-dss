"""Centralized bilingual (TR / EN) dictionary and domain label helpers."""

from __future__ import annotations

from typing import Any

SUPPORTED_LANGUAGES: tuple[str, ...] = ("tr", "en")
DEFAULT_LANGUAGE: str = "tr"

TRANSLATIONS: dict[str, dict[str, str]] = {
    "tr": {
        # Top bar & methodology popover
        "app_title": "Marmara Pina DSS",
        "app_subtitle": "Marmara Denizi Pinna nobilis ve Deniz Çayırı Koruma Karar Destek Sistemi",
        "topbar_methodology_btn": "ⓘ Metodoloji",
        "topbar_methodology_help": "Bilimsel kalibrasyon, birim maliyet varsayımları (TL) ve matematiksel yöntem özetini açın.",
        "topbar_lang_label": "Dil",
        "topbar_dataset_header": "Veri Seti Kapsamı",
        "topbar_stations_count": "İzleme İstasyonu",
        "topbar_candidates_count": "Aday Şamandıra Noktası",
        "topbar_interventions_count": "Müdahale Paketi",
        "topbar_total_pinna": "Toplam Pina Bireyi",
        "banner_title": "Bilimsel Parametrelere Dayalı Sentetik Simülasyon Prototipi",
        "banner_body": (
            "Bu karar destek sistemi; literatürdeki bilimsel parametrelere (birey başına "
            "~150 L/gün ≈ 54,75 m³/yıl filtrasyon, Erdek Körfezi jüvenil oranı ~0,57, "
            "deniz çayırlarında ~%84,4 pina payı, Tuzla 50–100 m² Cymodocea nodosa cepleri) "
            "göre kalibre edilmiş sentetik mekansal verilerle çalışır. Saha uygulaması "
            "öncesinde güncel arazi doğrulaması yapılmalıdır."
        ),
        "methodology_unit_cost_heading": "Birim Maliyet Varsayım Tablosu (TL)",
        "methodology_eur_scale_note": (
            "Referans ölçek notu: Tüm maliyetler ve optimizasyon modelleri TL bazlıdır; "
            "yaklaşık EUR karşılıkları 1 EUR ≈ {rate} TL (`APPROX_EUR_TO_TL`) ölçeğiyle gösterilir."
        ),
        "methodology_col_code": "Kod",
        "methodology_col_item": "Maliyet Kalemi",
        "methodology_col_cost_tl": "Birim Maliyet (TL)",
        "methodology_col_approx_eur": "Yaklaşık EUR",
        "methodology_col_notes": "Kapsam ve Notlar",
        "methodology_sci_heading": "Bilimsel Kalibrasyon Sabitleri",
        "methodology_col_param": "Parametre",
        "methodology_col_value": "Değer",
        "methodology_col_desc": "Açıklama",
        "sci_filtration_name": "Bireysel Filtrasyon Kapasitesi",
        "sci_filtration_desc": "Saatte ~6 L, günde ~150 L deniz suyu süzme kapasitesi.",
        "sci_seagrass_depth_name": "Maksimum Deniz Çayırı Derinliği",
        "sci_seagrass_depth_desc": "Marmara sentetik habitatlarında deniz çayırı derinlik üst sınırı.",
        "sci_pinna_share_name": "Deniz Çayırı İçi Pina Payı",
        "sci_pinna_share_desc": "Toplam Pina nobilis bireylerinin çayır habitatlarındaki hedef oranı.",
        "sci_erdek_juv_name": "Erdek Jüvenil Oranı Hedefi",
        "sci_erdek_juv_desc": "Erdek Körfezi popülasyon ağırlıklı genç birey oranı kalibrasyonu.",
        "sci_blue_carbon_name": "Mavi Karbon Tutulum Katsayıları",
        "sci_blue_carbon_desc": "Posidonia (5,5), Karışık (4,2), Cymodocea (2,8), Çıplak Kum (0,05) tCO2/ha/yıl.",
        "methodology_models_heading": "Matematiksel Yöntem Özeti",
        "methodology_models_body": (
            "- **Koruma Önceliği (AHP + TOPSIS):** Saaty ikili karşılaştırma özvektör ağırlıkları "
            "ve tutarlılık oranı ($CR < 0,10$) ile TOPSIS yakınlık skoru ($C^*$) hesaplanır; istasyonlar "
            "Ekolojik Değer × İnsan Baskısı 4-kadranına ayrılır.\n"
            "- **Mapa-Şamandıra Yerleşimi (MCLP):** PuLP/CBC karma-tamsayılı modeliyle bütçe (TL), "
            "$K_{\\max}$, $R_{\\text{kapsama}}$ ve minimum mesafe ($d_{\\min}$) kısıtları altında "
            "korunan talep maksimize edilir.\n"
            "- **Restorasyon Portföyü & Pareto:** 0-1 Sırt Çantası modeli önkoşul ve bölge-tür "
            "tekilliği altında çözülür; 2 adımlı $\\varepsilon$-kısıt yöntemiyle Pareto sınırı çıkarılır."
        ),
        # Main Modules (clean, zero prefix)
        "nav_module_label": "Modül",
        "tab_mcdm": "Koruma Önceliği",
        "tab_mooring": "Mapa-Şamandıra Yerleşimi",
        "tab_portfolio": "Restorasyon Portföyü",
        # Tab 1: MCDM
        "mcdm_controls_title": "Önceliklendirme Kontrolleri",
        "mcdm_controls_help": (
            "AHP senaryosunu seçin veya dört ekolojik/baskı kriterinin ağırlıklarını "
            "elle ayarlayarak TOPSIS skorlarını ve 4-kadran sınıflandırmasını güncelleyin."
        ),
        "mcdm_preset_label": "AHP Senaryosu",
        "mcdm_preset_help": "Ön tanımlı Saaty ikili karşılaştırma matrisinden türetilen özvektör ağırlıklarını yükler.",
        "mcdm_sliders_help": "Kaydırıcı değerleri anlık olarak toplam %100 olacak şekilde normalize edilir.",
        "mcdm_norm_weight": "Normalize: {summary}",
        "mcdm_zero_weight_warn": "Tüm ağırlıklar sıfır olduğu için eşit ağırlıklar (%25) uygulandı.",
        "mcdm_cr_label": "AHP Tutarlılık (CR)",
        "mcdm_cr_consistent": "Tutarlı (< 0,10)",
        "mcdm_cr_inconsistent": "Tutarsız (≥ 0,10)",
        "mcdm_cr_help": (
            "CR (Tutarlılık Oranı): İkili karşılaştırma matrisinin tutarlılığını ölçer; CR < 0,10 olması yargıların tutarlı olduğunu gösterir. "
            "CI (Tutarlılık İndeksi): (λ_max − n) / (n − 1) formülüyle matristeki sapmayı ölçer. "
            "λ_max (En Büyük Özdeğer): İdeal tutarlılıkta kriter sayısına (4) eşit olan matris özdeğeridir."
        ),
        "mcdm_ci_tooltip": "CI (Consistency Index / Tutarlılık İndeksi): İkili yargı matrisindeki sapmayı ölçen indeks: (λ_max − n) / (n − 1).",
        "mcdm_lmax_tooltip": "λ_max (Principal Eigenvalue / En Büyük Özdeğer): Tam tutarlı 4×4 matriste 4,0000'a eşit olan özdeğer.",
        "mcdm_cr_manual_tag": "Özel ayar",
        "mcdm_cr_metrics": "CI: {ci} · λ_max: {lmax}",
        "mcdm_kpi_stations": "İzleme İstasyonu",
        "mcdm_kpi_stations_sub": "{n} Marmara bölgesi",
        "mcdm_kpi_stations_help": "9 Marmara pilot bölgesindeki toplam izlenen kıyı istasyonu sayısı.",
        "mcdm_kpi_critical": "Acil Müdahale",
        "mcdm_kpi_share_sub": "%{pct} pay",
        "mcdm_kpi_critical_help": "Yüksek ekolojik değer ve yüksek demirleme baskısı taşıyan kritik istasyonlar.",
        "mcdm_kpi_absolute": "Mutlak Koruma",
        "mcdm_kpi_absolute_help": "Yüksek ekolojik değere sahip ancak düşük insan baskısı altındaki sığınak istasyonları.",
        "mcdm_kpi_pinna": "Toplam Pina",
        "mcdm_kpi_pinna_carbon_help": "Tüm istasyonlardaki toplam Pina nobilis birey sayısı ve yıllık mavi karbon tutulumu.",
        "mcdm_kpi_carbon_sub": "{carbon} tCO₂/yıl",
        "mcdm_view_map": "Mekânsal Harita",
        "mcdm_view_quadrant": "4-Kadran Analizi",
        "mcdm_view_sensitivity": "Ağırlık Duyarlılığı",
        "mcdm_view_table": "Sıralama Tablosu ({n})",
        "mcdm_quadrant_title": "Ekolojik Değer × İnsan Baskısı (4 Kadran)",
        "mcdm_axis_eco": "Ekolojik Değer Skoru (TOPSIS)",
        "mcdm_axis_pressure": "İnsan / Demirleme Baskısı Skoru",
        "mcdm_quad_critical": "Acil Müdahale",
        "mcdm_quad_absolute": "Mutlak Koruma",
        "mcdm_quad_high": "Yüksek Koruma",
        "mcdm_quad_restoration": "Restorasyon Önceliği",
        "mcdm_sensitivity_criterion_label": "Duyarlılık Kriteri",
        "mcdm_sensitivity_criterion_help": "Ağırlığı %5 ile %65 arasında taranarak istasyon sıralama kararlılığının test edileceği kriter.",
        "mcdm_sensitivity_chart_title": "Kriter Ağırlığına Göre Öncelik Skoru (İlk 8 İstasyon)",
        "mcdm_sensitivity_axis_x": "Hedef Kriter Ağırlığı",
        "mcdm_sensitivity_axis_y": "TOPSIS Öncelik Skoru (C*)",
        "mcdm_sensitivity_current_weight": "Mevcut (%{pct})",
        "mcdm_table_expander": "İstasyon Öncelik Sıralaması Tablosu ({n} istasyon)",
        "mcdm_stability_expander": "Sıralama Kararlılığı Özeti",
        # Tab 2: Eco-Mooring
        "mooring_controls_title": "Yerleşim Parametreleri",
        "mooring_controls_help": (
            "Maksimum Kapsama Yerleşim Problemi (MCLP) altında bütçe (TL), şamandıra sayısı, "
            "koruma yarıçapı ve minimum ara mesafe kısıtlarını belirleyin."
        ),
        "mooring_budget_label": "Yatırım Bütçesi (TL)",
        "mooring_budget_help": "Seçilecek eco-mooring şamandıralarının toplam kurulum maliyeti üst sınırı (TL).",
        "mooring_kmax_label": "Maks. Şamandıra (K_max)",
        "mooring_kmax_help": "Kurulabilecek en fazla mapa-şamandıra sayısı.",
        "mooring_radius_label": "Kapsama Yarıçapı R_kapsama (m)",
        "mooring_radius_help": "Bir eco-mooring şamandırasının demirleme hasarını önlediği koruma yarıçapı (metre).",
        "mooring_spacing_label": "Min. Ara Mesafe d_min (m)",
        "mooring_spacing_help": "İki şamandıra arasındaki zorunlu minimum güvenli salınım mesafesi (metre).",
        "mooring_weight_mode_label": "Talep Ağırlık Modu",
        "mooring_weight_mode_help": "İstasyonların kapsama önceliği: risk ağırlıklı pina, ham pina sayısı veya Koruma Önceliği sekmesindeki güncel TOPSIS skoru.",
        "mooring_mcdm_link_caption": "Koruma Önceliği sekmesindeki güncel TOPSIS skorları kullanılıyor.",
        "mooring_kpi_pinna": "Korunan Pina",
        "mooring_kpi_pinna_help": "Seçilen şamandıraların kapsama yarıçapı içinde koruma altına aldığı Pina nobilis birey sayısı.",
        "mooring_kpi_pinna_sub": "%{pct} kapsama",
        "mooring_kpi_filtration": "Korunan Filtrasyon (m³/yıl)",
        "mooring_kpi_filtration_sub": "54,75 m³/birey",
        "mooring_kpi_filtration_help": "Korunan bireylerin yıllık deniz suyu filtrasyon kapasitesi (54,75 m³/yıl × birey).",
        "mooring_kpi_prevented_loss": "Önlenen Yıllık Kayıp",
        "mooring_kpi_prevented_help": "Demirleme kaynaklı yıllık beklenen birey kaybından kurtarılan pina ve filtrasyon hacmi.",
        "mooring_kpi_prevented_sub": "{filt} m³/yıl",
        "mooring_kpi_stations": "Kapsanan İstasyon",
        "mooring_kpi_stations_help": "En az bir eco-mooring şamandırasının R_kapsama çemberi içinde kalan istasyon sayısı.",
        "mooring_kpi_stations_sub": "%{pct} oran",
        "mooring_kpi_buoys": "Seçilen Şamandıra",
        "mooring_kpi_buoys_help": "Kurulacak şamandıra adedi ve toplam tekne bağlama kapasitesi.",
        "mooring_kpi_buoys_sub": "{cap} tekne",
        "mooring_kpi_cost": "Toplam Maliyet (TL)",
        "mooring_kpi_cost_help": "Seçilen şamandıraların toplam kurulum maliyeti, yaklaşık EUR eşdeğeri ve bütçe kullanım oranı.",
        "mooring_kpi_cost_sub": "≈ {eur} · %{pct}",
        "mooring_kpi_carbon": "Mavi Karbon (tCO₂/yıl)",
        "mooring_kpi_carbon_help": "Kapsanan istasyonlardaki deniz çayırlarının yıllık karbon tutulumu.",
        "mooring_kpi_carbon_sub": "{area} m²",
        "mooring_kpi_conflicts": "Çakışan Çift (d_min)",
        "mooring_kpi_conflicts_help": "d_min kısıtı nedeniyle aynı anda seçilemeyen yakın aday çifti sayısı ve çözücü süresi.",
        "mooring_kpi_conflicts_sub": "{sec} sn · {status}",
        "mooring_empty_selection": "Mevcut bütçe veya kısıtlar altında seçilebilecek uygun eco-mooring noktası bulunamadı.",
        "mooring_view_map": "Yerleşim Haritası",
        "mooring_view_buoys": "Seçilen Şamandıralar ({n})",
        "mooring_view_coverage": "İstasyon Kapsaması ({covered}/{total})",
        "mooring_tables_expander": "Şamandıra Yerleşim ve İstasyon Kapsama Tabloları ({n_buoys} şamandıra)",
        "mooring_selected_table_title": "Seçilen Eco-Mooring Noktaları",
        "mooring_coverage_table_title": "İstasyon Kapsama Detayları",
        # Tab 3: Portfolio & Pareto
        "portfolio_controls_title": "Portföy Parametreleri",
        "portfolio_controls_help": (
            "Program bütçesi (TL), Pina–Mavi Karbon denge katsayısı (λ_pina) ve operasyonel "
            "kısıtlarla optimal müdahale portföyünü belirleyin."
        ),
        "portfolio_budget_label": "Program Bütçesi (TL)",
        "portfolio_budget_help": "Bölgesel koruma ve restorasyon paketleri için kullanılabilir toplam finansman (TL).",
        "portfolio_lambda_label": "Pina Ağırlığı (λ_pina)",
        "portfolio_lambda_help": "1,0 = tamamen Pina nobilis koruması; 0,0 = tamamen Mavi Karbon tutulumu odaklı.",
        "portfolio_prereq_label": "Önkoşul Kısıtı (Restorasyon → İzleme)",
        "portfolio_prereq_help": "Açıkken bir bölgede deniz çayırı restorasyonu seçilmesi için aynı bölgenin izleme paketi zorunludur.",
        "portfolio_exclusivity_label": "Bölge + Tür Başına Tek Paket",
        "portfolio_exclusivity_help": "Açıkken aynı bölgede aynı müdahale türünden (ör. standart ve genişletilmiş eco-mooring) yalnızca biri seçilebilir.",
        "portfolio_kpi_cost": "Portföy Maliyeti (TL)",
        "portfolio_kpi_cost_help": "Seçilen müdahale paketlerinin toplam TL maliyeti, yaklaşık EUR eşdeğeri ve bütçe kullanımı.",
        "portfolio_kpi_cost_sub": "≈ {eur} · %{pct}",
        "portfolio_kpi_pinna": "Korunan Pina",
        "portfolio_kpi_pinna_help": "Seçilen müdahale portföyü ile korunan toplam Pina nobilis bireyi ve yıllık filtrasyon.",
        "portfolio_kpi_pinna_sub": "{filt} m³/yıl",
        "portfolio_kpi_carbon": "Mavi Karbon (tCO₂/yıl)",
        "portfolio_kpi_carbon_help": "Seçilen portföyün sağladığı yıllık net mavi karbon tutulumu (tCO₂/yıl) ve normalize karbon skoru.",
        "portfolio_kpi_carbon_sub": "Skor: {score}",
        "portfolio_kpi_packages": "Paket / Bölge",
        "portfolio_kpi_packages_help": "Fonlanan toplam paket sayısı, kapsanan pilot bölge sayısı, normalize bileşik skor ve çözüm süresi ({sec} sn).",
        "portfolio_kpi_packages_sub": "Skor: {score}",
        "portfolio_view_pareto": "Pareto Sınırı",
        "portfolio_view_budget": "Bütçe Duyarlılığı",
        "portfolio_view_breakdown": "Maliyet Kırılımı",
        "portfolio_view_table": "Seçilen Paketler ({n})",
        "portfolio_spinner_solving": "Pareto sınırı ve bütçe duyarlılığı hesaplanıyor...",
        "download_csv_btn": "CSV İndir",
        "budget_fx_rate_note": "1 € ≈ {rate} TL",
        "portfolio_pareto_title": "Pareto Sınırı: Korunan Pina vs. Mavi Karbon",
        "portfolio_pareto_frontier_trace": "Baskın Olmayan Pareto Sınırı (ε-kısıt)",
        "portfolio_pareto_selected_trace": "Seçili Portföy (λ_pina = {lam})",
        "portfolio_pareto_axis_x": "Mavi Karbon Tutulumu (tCO₂/yıl)",
        "portfolio_pareto_axis_y": "Korunan Pina Bireyi (adet)",
        "portfolio_budget_curve_title": "Bütçe vs. Ekolojik Etki Eğrisi",
        "portfolio_budget_axis_x": "Bütçe (Milyon TL)",
        "portfolio_budget_axis_y1": "Korunan Pina Bireyi",
        "portfolio_budget_axis_y2": "Mavi Karbon (tCO₂/yıl)",
        "portfolio_budget_current_line": "Seçili Bütçe ({budget})",
        "portfolio_breakdown_type_title": "Müdahale Türüne Göre Maliyet (TL)",
        "portfolio_breakdown_region_title": "Bölgelere Göre Maliyet (TL)",
        "portfolio_empty_selection": "Mevcut bütçe ile seçilebilecek müdahale paketi bulunamadı.",
        "portfolio_table_expander": "Seçilen Müdahale Paketleri Tablosu ({n} paket)",
        # Shared labels & columns
        "col_rank": "Sıra",
        "col_station_id": "İstasyon ID",
        "col_station_name": "İstasyon Adı",
        "col_region": "Bölge",
        "col_seagrass": "Baskın Habitat",
        "col_seagrass_area": "Çayır Alanı (m²)",
        "col_pinna_count": "Pina (adet)",
        "col_juvenile_ratio": "Jüvenil Oranı",
        "col_blue_carbon": "Mavi Karbon (tCO₂/yıl)",
        "col_priority_score": "Öncelik Skoru (C*)",
        "col_eco_score": "Ekolojik Skor",
        "col_pressure_score": "Baskı Skoru",
        "col_conservation_class": "Koruma Sınıfı",
        "col_min_rank": "En İyi Sıra",
        "col_max_rank": "En Kötü Sıra",
        "col_rank_range": "Sıra Aralığı",
        "col_mean_score": "Ort. Skor",
        "col_score_std": "Skor Std. Sapma",
        "col_class_changes": "Sınıf Değişimi",
        "col_candidate_id": "Aday ID",
        "col_nearest_station": "En Yakın İstasyon",
        "col_depth_m": "Derinlik (m)",
        "col_install_cost_tl": "Kurulum Maliyeti (TL)",
        "col_boat_capacity": "Tekne Kapasitesi",
        "col_n_covered": "Kapsanan İstasyon",
        "col_covered_ids": "Kapsanan İstasyonlar",
        "col_is_covered": "Kapsanıyor",
        "col_demand_weight": "Talep Ağırlığı",
        "col_prevented_loss": "Önlenen Kayıp (birey/yıl)",
        "col_saved_filtration": "Korunan Filtrasyon (m³/yıl)",
        "col_covering_buoys": "Kapsayan Şamandıralar",
        "col_package_id": "Paket ID",
        "col_intervention_type": "Müdahale Türü",
        "col_scale_tier": "Ölçek Düzeyi",
        "col_cost_tl": "Maliyet (TL)",
        "col_duration_months": "Süre (Ay)",
        "col_prerequisite": "Önkoşul Paketi",
        "col_point_id": "Pareto Noktası",
        "col_n_packages": "Paket Sayısı",
        "col_n_regions": "Bölge Sayısı",
        "yes_label": "Evet",
        "no_label": "Hayır",
        "none_label": "Yok",
        # Map legends & popups
        "map_layer_habitats": "Deniz Çayırı Habitatları",
        "map_layer_stations_class": "İstasyonlar (Koruma Sınıfı)",
        "map_layer_coverage_circles": "Koruma Çemberleri (R_kapsama)",
        "map_layer_selected_buoys": "Seçilen Eco-Mooring Şamandıraları",
        "map_layer_stations_coverage": "İstasyon Kapsama Durumu",
        "map_layer_unselected_candidates": "Seçilmeyen Aday Noktalar",
        "map_legend_mcdm_title": "Koruma Sınıfları",
        "map_legend_mooring_title": "Eco-Mooring Yerleşimi",
        "map_legend_selected_buoy": "Seçilen Şamandıra",
        "map_legend_coverage_zone": "Koruma Çemberi",
        "map_legend_covered_station": "Kapsanan İstasyon",
        "map_legend_uncovered_station": "Kapsanmayan İstasyon",
        "map_status_covered": "Kapsandı",
        "map_status_uncovered": "Kapsam Dışı",
        "map_risk_level": "Demirleme Riski",
        # Domain enums
        "region_erdek_bay": "Erdek Körfezi",
        "region_kapidag_peninsula": "Kapıdağ Yarımadası",
        "region_marmara_island": "Marmara Adası",
        "region_avsa_island": "Avşa Adası",
        "region_pasalimani_island": "Paşalimanı Adası",
        "region_tuzla_coast": "Tuzla Kıyısı",
        "region_princes_islands": "Adalar (Prens Adaları)",
        "region_armutlu_gemlik": "Armutlu / Gemlik",
        "region_canakkale_transition": "Çanakkale Geçiş Bölgesi",
        "class_critical_intervention": "Acil Müdahale",
        "class_absolute_protection": "Mutlak Koruma",
        "class_high_protection": "Yüksek Koruma",
        "class_restoration_priority": "Restorasyon Önceliği",
        "seagrass_posidonia_oceanica": "Posidonia oceanica",
        "seagrass_cymodocea_nodosa": "Cymodocea nodosa",
        "seagrass_mixed_seagrass": "Karışık Deniz Çayırı",
        "seagrass_bare_sand": "Çıplak Kum / Zostera Dışı",
        "risk_low": "Düşük",
        "risk_medium": "Orta",
        "risk_high": "Yüksek",
        "risk_critical": "Kritik",
        "intervention_eco_mooring": "Eco-Mooring (Mapa-Şamandıra)",
        "intervention_monitoring": "Bilimsel İzleme (PİNA-İZ / ÇAYIR-İZ)",
        "intervention_seagrass_restoration": "Deniz Çayırı Restorasyonu",
        "intervention_awareness": "Kıyı Farkındalık ve Marina Eğitimi",
        "tier_standard": "Standart",
        "tier_expanded": "Genişletilmiş",
        "criterion_habitat_area_continuity": "Deniz Çayırı Alanı & Süreklilik",
        "criterion_juvenile_ratio": "Jüvenil Pina Oranı",
        "criterion_blue_carbon": "Mavi Karbon Kapasitesi",
        "criterion_anchoring_pressure": "Demirleme & İnsan Baskısı",
        "criterion_habitat_area_continuity_help": "Log-ölçekli çayır alanı (m²) ve habitat süreklilik indeksinin eşit ağırlıklı birleşimi.",
        "criterion_juvenile_ratio_help": "İstasyondaki genç (jüvenil) Pinna nobilis bireylerinin toplam nüfusa oranı.",
        "criterion_blue_carbon_help": "Habitat türü ve sürekliliğine bağlı yıllık karbon tutulum kapasitesi (tCO₂/yıl).",
        "criterion_anchoring_pressure_help": "Tekne demirleme yoğunluğu ve antropojenik ölüm baskısı indeksi (0–100).",
        "preset_balanced": "Dengeli Koruma",
        "preset_ecological_refuge": "Ekolojik Sığınak Odaklı",
        "preset_urgent_threat": "Acil Demirleme Tehdidi",
        "preset_blue_carbon_focus": "Mavi Karbon Odaklı",
        "preset_custom": "Özel Ağırlıklar",
        "weight_mode_risk_weighted_pinna": "Risk Ağırlıklı Pina (Pina × Ölüm Riski)",
        "weight_mode_pinna_count": "Toplam Pina Birey Sayısı",
        "weight_mode_mcdm_priority": "Koruma Önceliği Skoru (TOPSIS)",
        "unit_cost_eco_mooring_unit_label": "Tekil eco-mooring (mapa-şamandıra) birimi",
        "unit_cost_eco_mooring_unit_notes": "Helisel ankrajlı mapa-şamandıra; derinliğe göre ~195–295 bin TL arasında değişir.",
        "unit_cost_eco_mooring_standard_label": "Eco-mooring paketi (standart)",
        "unit_cost_eco_mooring_standard_notes": "4 adet eco-mooring şamandırası + kıyı demirleme yasağı tabelaları.",
        "unit_cost_eco_mooring_expanded_label": "Eco-mooring paketi (genişletilmiş)",
        "unit_cost_eco_mooring_expanded_notes": "8 adet eco-mooring şamandırası + akustik/yüzey sınır işaretleyicileri.",
        "unit_cost_monitoring_label": "PİNA-İZ / ÇAYIR-İZ izleme istasyonu",
        "unit_cost_monitoring_notes": "Bilimsel dalış, birey markalama ve 12 aylık transekt izleme çalışması.",
        "unit_cost_seagrass_restoration_label": "Deniz çayırı restorasyon paketi",
        "unit_cost_seagrass_restoration_notes": "Transplantasyon çerçeveleri, sediment stabilizasyonu ve 24 aylık takip.",
        "unit_cost_awareness_label": "Kıyı farkındalık ve marina eğitimi",
        "unit_cost_awareness_notes": "Marina/balıkçı atölyeleri, dijital demirleme haritası ve bilgilendirme panoları.",
    },
    "en": {
        # Top bar & methodology popover
        "app_title": "Marmara Pina DSS",
        "app_subtitle": "Sea of Marmara Pinna nobilis & Seagrass Conservation Decision Support System",
        "topbar_methodology_btn": "ⓘ Methodology",
        "topbar_methodology_help": "Inspect scientific calibration, unit cost assumptions (TL), and optimization methodology.",
        "topbar_lang_label": "Language",
        "topbar_dataset_header": "Dataset Coverage",
        "topbar_stations_count": "Monitoring Stations",
        "topbar_candidates_count": "Candidate Mooring Sites",
        "topbar_interventions_count": "Intervention Packages",
        "topbar_total_pinna": "Total Pinna Individuals",
        "banner_title": "Synthetic Simulation Prototype Grounded in Scientific Parameters",
        "banner_body": (
            "This decision support system operates on synthetic spatial and operational datasets "
            "calibrated to Sea of Marmara literature (~150 L/day ≈ 54.75 m³/yr filtration per "
            "individual, ~0.57 Erdek Bay juvenile ratio, ~84.4% Pinna share in seagrass meadows, "
            "and 50–100 m² Tuzla Cymodocea nodosa pockets). Field validation is required prior to deployment."
        ),
        "methodology_unit_cost_heading": "Unit Cost Assumptions Table (TL)",
        "methodology_eur_scale_note": (
            "Reference scale note: All optimization models and costs are denominated in TL; "
            "approximate EUR equivalents use the reference scale 1 EUR ≈ {rate} TL (`APPROX_EUR_TO_TL`)."
        ),
        "methodology_col_code": "Code",
        "methodology_col_item": "Cost Item",
        "methodology_col_cost_tl": "Unit Cost (TL)",
        "methodology_col_approx_eur": "Approx. EUR",
        "methodology_col_notes": "Scope & Notes",
        "methodology_sci_heading": "Scientific Calibration Constants",
        "methodology_col_param": "Parameter",
        "methodology_col_value": "Value",
        "methodology_col_desc": "Description",
        "sci_filtration_name": "Individual Filtration Capacity",
        "sci_filtration_desc": "~6 L/hour (~150 L/day) seawater filtration rate per Pinna nobilis.",
        "sci_seagrass_depth_name": "Max Seagrass Depth",
        "sci_seagrass_depth_desc": "Upper depth bound for synthetic Sea of Marmara seagrass meadows.",
        "sci_pinna_share_name": "Seagrass Pinna Share",
        "sci_pinna_share_desc": "Target share of total Pinna nobilis population residing in seagrass beds.",
        "sci_erdek_juv_name": "Erdek Juvenile Ratio Target",
        "sci_erdek_juv_desc": "Population-weighted juvenile ratio calibration for Erdek Bay.",
        "sci_blue_carbon_name": "Blue Carbon Sequestration Rates",
        "sci_blue_carbon_desc": "Posidonia (5.5), Mixed (4.2), Cymodocea (2.8), Bare Sand (0.05) tCO2/ha/yr.",
        "methodology_models_heading": "Mathematical Methodology Summary",
        "methodology_models_body": (
            "- **Conservation Priority (AHP + TOPSIS):** Saaty pairwise eigenvector weights and "
            "Consistency Ratio ($CR < 0.10$) feed TOPSIS closeness ($C^*$) and the Ecological Value × "
            "Human Pressure 4-class zoning matrix.\n"
            "- **Eco-Mooring Placement (MCLP):** PuLP/CBC mixed-integer linear programming maximizes "
            "covered demand under budget (TL), $K_{\\max}$, coverage radius ($R_{\\text{coverage}}$), "
            "and minimum spacing ($d_{\\min}$) constraints.\n"
            "- **Restoration Portfolio & Pareto:** 0-1 Knapsack optimization with region-type "
            "exclusivity and monitoring-before-restoration prerequisites; 2-step lexicographic "
            "$\\varepsilon$-constraint optimization extracts the non-dominated Pareto frontier."
        ),
        # Main Modules (clean, zero prefix)
        "nav_module_label": "Module",
        "tab_mcdm": "Conservation Priority",
        "tab_mooring": "Eco-Mooring Placement",
        "tab_portfolio": "Restoration Portfolio",
        # Tab 1: MCDM
        "mcdm_controls_title": "Prioritization Controls",
        "mcdm_controls_help": (
            "Select an AHP preset or adjust the four ecological/pressure weights directly "
            "to update TOPSIS scores and the 4-quadrant conservation classification."
        ),
        "mcdm_preset_label": "AHP Scenario",
        "mcdm_preset_help": "Loads eigenvector weights derived from a predefined Saaty pairwise comparison matrix.",
        "mcdm_sliders_help": "Slider values are automatically normalized to sum to 100%.",
        "mcdm_norm_weight": "Normalized: {summary}",
        "mcdm_zero_weight_warn": "All weights were set to zero; falling back to equal weights (25% each).",
        "mcdm_cr_label": "AHP Consistency (CR)",
        "mcdm_cr_consistent": "Consistent (< 0.10)",
        "mcdm_cr_inconsistent": "Inconsistent (≥ 0.10)",
        "mcdm_cr_help": (
            "CR (Consistency Ratio): Measures matrix consistency; CR < 0.10 indicates consistent judgments. "
            "CI (Consistency Index): (λ_max − n) / (n − 1) deviation from perfect consistency. "
            "λ_max (Principal Eigenvalue): Matrix principal eigenvalue, equal to n (4) when perfectly consistent."
        ),
        "mcdm_ci_tooltip": "CI (Consistency Index): Measures judgment matrix deviation via (λ_max − n) / (n − 1).",
        "mcdm_lmax_tooltip": "λ_max (Principal Eigenvalue): Equals 4.0000 for a perfectly consistent 4×4 pairwise matrix.",
        "mcdm_cr_manual_tag": "Custom sliders",
        "mcdm_cr_metrics": "CI: {ci} · λ_max: {lmax}",
        "mcdm_kpi_stations": "Monitoring Stations",
        "mcdm_kpi_stations_sub": "{n} Marmara regions",
        "mcdm_kpi_stations_help": "Total coastal stations monitored across 9 Sea of Marmara pilot regions.",
        "mcdm_kpi_critical": "Critical Intervention",
        "mcdm_kpi_share_sub": "{pct}% share",
        "mcdm_kpi_critical_help": "Stations combining high ecological value with severe anchoring pressure.",
        "mcdm_kpi_absolute": "Absolute Protection",
        "mcdm_kpi_absolute_help": "High ecological value refuge stations experiencing lower anchoring pressure.",
        "mcdm_kpi_pinna": "Total Pinna",
        "mcdm_kpi_pinna_carbon_help": "Total Pinna nobilis individuals and annual blue carbon sequestration across all stations.",
        "mcdm_kpi_carbon_sub": "{carbon} tCO₂/yr",
        "mcdm_view_map": "Spatial Map",
        "mcdm_view_quadrant": "4-Quadrant Analysis",
        "mcdm_view_sensitivity": "Weight Sensitivity",
        "mcdm_view_table": "Ranking Table ({n})",
        "mcdm_quadrant_title": "Ecological Value × Human Pressure (4 Quadrants)",
        "mcdm_axis_eco": "Ecological Value Score (TOPSIS)",
        "mcdm_axis_pressure": "Human / Anchoring Pressure Score",
        "mcdm_quad_critical": "Critical Intervention",
        "mcdm_quad_absolute": "Absolute Protection",
        "mcdm_quad_high": "High Protection",
        "mcdm_quad_restoration": "Restoration Priority",
        "mcdm_sensitivity_criterion_label": "Sensitivity Criterion",
        "mcdm_sensitivity_criterion_help": "Criterion swept from 5% to 65% weight to evaluate station rank stability.",
        "mcdm_sensitivity_chart_title": "Priority Score Trajectory Across Criterion Weight (Top 8 Stations)",
        "mcdm_sensitivity_axis_x": "Target Criterion Weight",
        "mcdm_sensitivity_axis_y": "TOPSIS Priority Score (C*)",
        "mcdm_sensitivity_current_weight": "Current ({pct}%)",
        "mcdm_table_expander": "Station Priority Ranking Table ({n} stations)",
        "mcdm_stability_expander": "Rank Stability Summary",
        # Tab 2: Eco-Mooring
        "mooring_controls_title": "Placement Parameters",
        "mooring_controls_help": (
            "Configure budget (TL), buoy cardinality, protection radius, and minimum inter-buoy "
            "spacing for the Maximal Covering Location Problem (MCLP)."
        ),
        "mooring_budget_label": "Deployment Budget (TL)",
        "mooring_budget_help": "Maximum total installation budget (TL) for selected eco-mooring buoys.",
        "mooring_kmax_label": "Max Buoys (K_max)",
        "mooring_kmax_help": "Upper limit on the number of eco-mooring buoys to deploy.",
        "mooring_radius_label": "Coverage Radius R_coverage (m)",
        "mooring_radius_help": "Protection radius (meters) within which a buoy shields stations from anchoring.",
        "mooring_spacing_label": "Min. Spacing d_min (m)",
        "mooring_spacing_help": "Mandatory minimum safe swing-clearance spacing between any two buoys (meters).",
        "mooring_weight_mode_label": "Demand Weight Mode",
        "mooring_weight_mode_help": "Station coverage priority: risk-weighted Pinna, raw Pinna count, or live TOPSIS score from Conservation Priority.",
        "mooring_mcdm_link_caption": "Using live TOPSIS priority scores from Conservation Priority.",
        "mooring_kpi_pinna": "Protected Pinna",
        "mooring_kpi_pinna_help": "Number of Pinna nobilis individuals protected within selected buoy coverage circles.",
        "mooring_kpi_pinna_sub": "{pct}% of total",
        "mooring_kpi_filtration": "Saved Filtration (m³/yr)",
        "mooring_kpi_filtration_sub": "54.75 m³/ind.",
        "mooring_kpi_filtration_help": "Annual seawater filtration volume protected (54.75 m³/yr × protected individuals).",
        "mooring_kpi_prevented_loss": "Prevented Annual Loss",
        "mooring_kpi_prevented_help": "Expected annual Pinna loss and filtration volume saved from anchoring mortality.",
        "mooring_kpi_prevented_sub": "{filt} m³/yr",
        "mooring_kpi_stations": "Covered Stations",
        "mooring_kpi_stations_help": "Stations lying within R_coverage of at least one selected eco-mooring buoy.",
        "mooring_kpi_stations_sub": "{pct}% covered",
        "mooring_kpi_buoys": "Selected Buoys",
        "mooring_kpi_buoys_help": "Number of selected buoys and total recreational boat mooring capacity.",
        "mooring_kpi_buoys_sub": "{cap} boats",
        "mooring_kpi_cost": "Total Cost (TL)",
        "mooring_kpi_cost_help": "Total installation cost in TL, approximate EUR equivalent, and budget utilization.",
        "mooring_kpi_cost_sub": "≈ {eur} · {pct}%",
        "mooring_kpi_carbon": "Blue Carbon (tCO₂/yr)",
        "mooring_kpi_carbon_help": "Annual carbon sequestration across covered seagrass stations.",
        "mooring_kpi_carbon_sub": "{area} m²",
        "mooring_kpi_conflicts": "Conflict Pairs (d_min)",
        "mooring_kpi_conflicts_help": "Nearby candidate pairs mutually excluded by d_min and CBC solver runtime.",
        "mooring_kpi_conflicts_sub": "{sec} s · {status}",
        "mooring_empty_selection": "No feasible eco-mooring sites can be selected under the current budget or constraints.",
        "mooring_view_map": "Placement Map",
        "mooring_view_buoys": "Selected Buoys ({n})",
        "mooring_view_coverage": "Station Coverage ({covered}/{total})",
        "mooring_tables_expander": "Selected Buoys & Station Coverage Tables ({n_buoys} buoys)",
        "mooring_selected_table_title": "Selected Eco-Mooring Sites",
        "mooring_coverage_table_title": "Station Coverage Details",
        # Tab 3: Portfolio & Pareto
        "portfolio_controls_title": "Portfolio Parameters",
        "portfolio_controls_help": (
            "Set total program budget (TL), the Pinna–Blue Carbon trade-off weight (λ_pinna), "
            "and operational constraints for the 0-1 Knapsack solver."
        ),
        "portfolio_budget_label": "Program Budget (TL)",
        "portfolio_budget_help": "Total funding (TL) available across regional conservation and restoration packages.",
        "portfolio_lambda_label": "Pinna Weight (λ_pinna)",
        "portfolio_lambda_help": "1.0 = purely Pinna nobilis focused; 0.0 = purely Blue Carbon focused.",
        "portfolio_prereq_label": "Prerequisites (Restoration → Monitoring)",
        "portfolio_prereq_help": "When enabled, funding seagrass restoration in a region requires its monitoring package.",
        "portfolio_exclusivity_label": "Single Package per Region & Type",
        "portfolio_exclusivity_help": "When enabled, at most one tier per intervention type (e.g., standard vs. expanded eco-mooring) is chosen per region.",
        "portfolio_kpi_cost": "Portfolio Cost (TL)",
        "portfolio_kpi_cost_help": "Total TL cost of funded packages, approximate EUR equivalent, and budget utilization.",
        "portfolio_kpi_cost_sub": "≈ {eur} · {pct}%",
        "portfolio_kpi_pinna": "Protected Pinna",
        "portfolio_kpi_pinna_help": "Total Pinna nobilis individuals protected by the funded portfolio and annual filtration.",
        "portfolio_kpi_pinna_sub": "{filt} m³/yr",
        "portfolio_kpi_carbon": "Blue Carbon (tCO₂/yr)",
        "portfolio_kpi_carbon_help": "Annual net blue carbon sequestration delivered by the funded portfolio (tCO₂/yr) and normalized carbon score.",
        "portfolio_kpi_carbon_sub": "Score: {score}",
        "portfolio_kpi_packages": "Packages / Regions",
        "portfolio_kpi_packages_help": "Funded package count, distinct pilot regions covered, normalized composite score, and solve time ({sec} s).",
        "portfolio_kpi_packages_sub": "Score: {score}",
        "portfolio_view_pareto": "Pareto Frontier",
        "portfolio_view_budget": "Budget Sensitivity",
        "portfolio_view_breakdown": "Cost Breakdown",
        "portfolio_view_table": "Selected Packages ({n})",
        "portfolio_spinner_solving": "Computing Pareto frontier & budget sensitivity...",
        "download_csv_btn": "Download CSV",
        "budget_fx_rate_note": "1 € ≈ {rate} TL",
        "portfolio_pareto_title": "Pareto Frontier: Protected Pinna vs. Blue Carbon",
        "portfolio_pareto_frontier_trace": "Non-Dominated Pareto Frontier (ε-constraint)",
        "portfolio_pareto_selected_trace": "Selected Portfolio (λ_pinna = {lam})",
        "portfolio_pareto_axis_x": "Blue Carbon Sequestration (tCO₂/yr)",
        "portfolio_pareto_axis_y": "Protected Pinna Individuals (count)",
        "portfolio_budget_curve_title": "Budget vs. Ecological Impact Curve",
        "portfolio_budget_axis_x": "Budget (Million TL)",
        "portfolio_budget_axis_y1": "Protected Pinna Individuals",
        "portfolio_budget_axis_y2": "Blue Carbon (tCO₂/yr)",
        "portfolio_budget_current_line": "Selected Budget ({budget})",
        "portfolio_breakdown_type_title": "Cost by Intervention Type (TL)",
        "portfolio_breakdown_region_title": "Cost by Region (TL)",
        "portfolio_empty_selection": "No intervention packages can be funded under the current budget.",
        "portfolio_table_expander": "Selected Intervention Packages Table ({n} packages)",
        # Shared labels & columns
        "col_rank": "Rank",
        "col_station_id": "Station ID",
        "col_station_name": "Station Name",
        "col_region": "Region",
        "col_seagrass": "Dominant Habitat",
        "col_seagrass_area": "Seagrass Area (m²)",
        "col_pinna_count": "Pinna (count)",
        "col_juvenile_ratio": "Juvenile Ratio",
        "col_blue_carbon": "Blue Carbon (tCO₂/yr)",
        "col_priority_score": "Priority Score (C*)",
        "col_eco_score": "Ecological Score",
        "col_pressure_score": "Pressure Score",
        "col_conservation_class": "Conservation Class",
        "col_min_rank": "Best Rank",
        "col_max_rank": "Worst Rank",
        "col_rank_range": "Rank Range",
        "col_mean_score": "Mean Score",
        "col_score_std": "Score Std. Dev.",
        "col_class_changes": "Class Shifts",
        "col_candidate_id": "Candidate ID",
        "col_nearest_station": "Nearest Station",
        "col_depth_m": "Depth (m)",
        "col_install_cost_tl": "Install Cost (TL)",
        "col_boat_capacity": "Boat Capacity",
        "col_n_covered": "Covered Stations",
        "col_covered_ids": "Covered Station IDs",
        "col_is_covered": "Covered",
        "col_demand_weight": "Demand Weight",
        "col_prevented_loss": "Prevented Loss (ind./yr)",
        "col_saved_filtration": "Saved Filtration (m³/yr)",
        "col_covering_buoys": "Covering Buoys",
        "col_package_id": "Package ID",
        "col_intervention_type": "Intervention Type",
        "col_scale_tier": "Scale Tier",
        "col_cost_tl": "Cost (TL)",
        "col_duration_months": "Duration (Months)",
        "col_prerequisite": "Prerequisite Package",
        "col_point_id": "Pareto Point",
        "col_n_packages": "Packages",
        "col_n_regions": "Regions",
        "yes_label": "Yes",
        "no_label": "No",
        "none_label": "None",
        # Map legends & popups
        "map_layer_habitats": "Seagrass Habitats",
        "map_layer_stations_class": "Stations (Conservation Class)",
        "map_layer_coverage_circles": "Coverage Circles (R_coverage)",
        "map_layer_selected_buoys": "Selected Eco-Mooring Buoys",
        "map_layer_stations_coverage": "Station Coverage Status",
        "map_layer_unselected_candidates": "Unselected Candidate Sites",
        "map_legend_mcdm_title": "Conservation Classes",
        "map_legend_mooring_title": "Eco-Mooring Deployment",
        "map_legend_selected_buoy": "Selected Buoy",
        "map_legend_coverage_zone": "Coverage Radius",
        "map_legend_covered_station": "Covered Station",
        "map_legend_uncovered_station": "Uncovered Station",
        "map_status_covered": "Covered",
        "map_status_uncovered": "Uncovered",
        "map_risk_level": "Anchoring Risk",
        # Domain enums
        "region_erdek_bay": "Erdek Bay",
        "region_kapidag_peninsula": "Kapidag Peninsula",
        "region_marmara_island": "Marmara Island",
        "region_avsa_island": "Avsa Island",
        "region_pasalimani_island": "Pasalimani Island",
        "region_tuzla_coast": "Tuzla Coast",
        "region_princes_islands": "Princes' Islands",
        "region_armutlu_gemlik": "Armutlu / Gemlik",
        "region_canakkale_transition": "Canakkale Transition Zone",
        "class_critical_intervention": "Critical Intervention",
        "class_absolute_protection": "Absolute Protection",
        "class_high_protection": "High Protection",
        "class_restoration_priority": "Restoration Priority",
        "seagrass_posidonia_oceanica": "Posidonia oceanica",
        "seagrass_cymodocea_nodosa": "Cymodocea nodosa",
        "seagrass_mixed_seagrass": "Mixed Seagrass",
        "seagrass_bare_sand": "Bare Sand",
        "risk_low": "Low",
        "risk_medium": "Medium",
        "risk_high": "High",
        "risk_critical": "Critical",
        "intervention_eco_mooring": "Eco-Mooring",
        "intervention_monitoring": "Scientific Monitoring (PINA-IZ / CAYIR-IZ)",
        "intervention_seagrass_restoration": "Seagrass Restoration",
        "intervention_awareness": "Coastal Awareness & Marina Outreach",
        "tier_standard": "Standard",
        "tier_expanded": "Expanded",
        "criterion_habitat_area_continuity": "Seagrass Area & Continuity",
        "criterion_juvenile_ratio": "Juvenile Pinna Ratio",
        "criterion_blue_carbon": "Blue Carbon Capacity",
        "criterion_anchoring_pressure": "Anchoring & Human Pressure",
        "criterion_habitat_area_continuity_help": "Equal blend of log-scaled seagrass area (m²) and habitat continuity index.",
        "criterion_juvenile_ratio_help": "Proportion of juvenile Pinna nobilis individuals at each station.",
        "criterion_blue_carbon_help": "Annual blue carbon sequestration capacity (tCO₂/yr) by species and continuity.",
        "criterion_anchoring_pressure_help": "Recreational boat anchoring intensity and anthropogenic mortality pressure (0–100).",
        "preset_balanced": "Balanced Conservation",
        "preset_ecological_refuge": "Ecological Refuge Focus",
        "preset_urgent_threat": "Urgent Anchoring Threat",
        "preset_blue_carbon_focus": "Blue Carbon Focus",
        "preset_custom": "Custom Weights",
        "weight_mode_risk_weighted_pinna": "Risk-Weighted Pinna (Count × Mortality Risk)",
        "weight_mode_pinna_count": "Total Pinna Count",
        "weight_mode_mcdm_priority": "Conservation Priority Score (TOPSIS)",
        "unit_cost_eco_mooring_unit_label": "Single eco-mooring buoy (baseline)",
        "unit_cost_eco_mooring_unit_notes": "Helical-anchor mooring buoy; varies ~195k–295k TL by depth and substrate.",
        "unit_cost_eco_mooring_standard_label": "Eco-mooring package (standard)",
        "unit_cost_eco_mooring_standard_notes": "4 eco-mooring buoys + coastal no-anchor signage.",
        "unit_cost_eco_mooring_expanded_label": "Eco-mooring package (expanded)",
        "unit_cost_eco_mooring_expanded_notes": "8 eco-mooring buoys + acoustic/surface boundary markers.",
        "unit_cost_monitoring_label": "PINA-IZ / CAYIR-IZ monitoring station",
        "unit_cost_monitoring_notes": "Scientific diving, individual tagging, and 12-month transect surveys.",
        "unit_cost_seagrass_restoration_label": "Seagrass restoration package",
        "unit_cost_seagrass_restoration_notes": "Transplantation frames, sediment stabilization, and 24-month follow-up.",
        "unit_cost_awareness_label": "Coastal awareness & marina outreach",
        "unit_cost_awareness_notes": "Marina/fisher workshops, digital anchoring map, and coastal boards.",
    },
}


def resolve_language(lang: str | None) -> str:
    """Return a supported language code, defaulting to Turkish ('tr')."""
    if lang in SUPPORTED_LANGUAGES:
        return str(lang)
    return DEFAULT_LANGUAGE


def t(key: str, lang: str = DEFAULT_LANGUAGE, **kwargs: Any) -> str:
    """Translate a UI key into the requested language and optionally format placeholders."""
    resolved_lang = resolve_language(lang)
    catalog = TRANSLATIONS[resolved_lang]
    if key not in catalog:
        raise KeyError(f"Missing translation key '{key}' for language '{resolved_lang}'.")
    text = catalog[key]
    return text.format(**kwargs) if kwargs else text


def region_label(code: str, lang: str = DEFAULT_LANGUAGE) -> str:
    """Return localized display label for a Marmara pilot region code."""
    return t(f"region_{code}", lang)


def conservation_class_label(code: str, lang: str = DEFAULT_LANGUAGE) -> str:
    """Return localized display label for a TURMEPA-MCBU conservation class."""
    return t(f"class_{code}", lang)


def seagrass_label(code: str, lang: str = DEFAULT_LANGUAGE) -> str:
    """Return localized display label for a dominant seagrass/substrate type."""
    return t(f"seagrass_{code}", lang)


def risk_level_label(code: str, lang: str = DEFAULT_LANGUAGE) -> str:
    """Return localized display label for an anchoring risk level."""
    return t(f"risk_{code}", lang)


def intervention_type_label(code: str, lang: str = DEFAULT_LANGUAGE) -> str:
    """Return localized display label for a restoration/conservation intervention type."""
    return t(f"intervention_{code}", lang)


def scale_tier_label(code: str, lang: str = DEFAULT_LANGUAGE) -> str:
    """Return localized display label for a package scale tier."""
    return t(f"tier_{code}", lang)


def criterion_label(code: str, lang: str = DEFAULT_LANGUAGE) -> str:
    """Return localized display label for an MCDM evaluation criterion."""
    return t(f"criterion_{code}", lang)


def criterion_help(code: str, lang: str = DEFAULT_LANGUAGE) -> str:
    """Return localized tooltip help text for an MCDM evaluation criterion."""
    return t(f"criterion_{code}_help", lang)


def ahp_preset_label(code: str, lang: str = DEFAULT_LANGUAGE) -> str:
    """Return localized display label for an AHP scenario preset."""
    return t(f"preset_{code}", lang)


def weight_mode_label(code: str, lang: str = DEFAULT_LANGUAGE) -> str:
    """Return localized display label for an eco-mooring demand weight mode."""
    return t(f"weight_mode_{code}", lang)


def unit_cost_label(code: str, lang: str = DEFAULT_LANGUAGE) -> str:
    """Return localized display label for a UnitCostAssumption code."""
    return t(f"unit_cost_{code}_label", lang)


def unit_cost_notes(code: str, lang: str = DEFAULT_LANGUAGE) -> str:
    """Return localized scope notes for a UnitCostAssumption code."""
    return t(f"unit_cost_{code}_notes", lang)
