"""Centralized bilingual (TR / EN) dictionary and domain label helpers."""

from __future__ import annotations

from typing import Any

SUPPORTED_LANGUAGES: tuple[str, ...] = ("tr", "en")
DEFAULT_LANGUAGE: str = "tr"

TRANSLATIONS: dict[str, dict[str, str]] = {
    "tr": {
        # App shell & sidebar
        "app_title": "Marmara Blue-DSS",
        "app_subtitle": "Marmara Denizi *Pinna nobilis* ve Deniz Çayırı Koruma Karar Destek Sistemi",
        "sidebar_brand_caption": "Marmara Denizi Ekolojik Karar Destek Prototipi",
        "sidebar_lang_label": "Dil / Language",
        "sidebar_lang_tr": "Türkçe (TR)",
        "sidebar_lang_en": "English (EN)",
        "sidebar_dataset_header": "Veri Seti Özeti",
        "sidebar_stations_count": "İzleme İstasyonu",
        "sidebar_candidates_count": "Eco-Mooring Aday Noktası",
        "sidebar_interventions_count": "Müdahale Paketi",
        "sidebar_total_pinna": "Toplam Pina Bireyi",
        "sidebar_scope_header": "Ekolojik Kapsam ve Kalibrasyon",
        "sidebar_scope_body": (
            "Model; Erdek Körfezi, Kapıdağ, Marmara Adaları, Tuzla mikro-cepleri, "
            "Adalar, Armutlu/Gemlik ve Çanakkale geçiş koridorunu kapsayan 9 pilot bölge "
            "ve 32 istasyon üzerinde kalibre edilmiştir."
        ),
        "sidebar_workflow_header": "Modül Akışı",
        "sidebar_workflow_body": (
            "1) AHP + TOPSIS istasyon önceliklendirmesi\n"
            "2) MCLP ile eco-mooring şamandıra yerleşimi\n"
            "3) Çok amaçlı portföy ve Pareto sınırı optimizasyonu"
        ),
        # Banner & methodology expander
        "banner_title": "Bilimsel Parametrelere Dayalı Sentetik Simülasyon Prototipi",
        "banner_body": (
            "Bu karar destek sistemi; literatürdeki bilimsel parametrelere (ör. birey başına "
            "~150 L/gün ≈ 54,75 m³/yıl filtrasyon kapasitesi, Erdek Körfezi jüvenil oranı ~0,57, "
            "deniz çayırlarında ~%84,4 pina yoğunluğu, Tuzla 50–100 m² Cymodocea nodosa cepleri) "
            "dayalı olarak üretilmiş sentetik mekansal ve operasyonel verilerle çalışır. "
            "Gerçek saha uygulama kararları öncesinde güncel arazi doğrulaması yapılmalıdır."
        ),
        "methodology_expander_title": "Metodoloji, Bilimsel Parametreler ve Birim Maliyet Varsayımları (TL)",
        "methodology_unit_cost_heading": "Birim Maliyet Varsayım Tablosu (TL)",
        "methodology_eur_scale_note": (
            "Referans ölçek notu: Tüm optimizasyon hesaplamaları ve maliyetler TL bazlıdır; "
            "uluslararası okuyucular için yaklaşık EUR karşılıkları 1 EUR ≈ {rate} TL "
            "referans kuru (`APPROX_EUR_TO_TL`) üzerinden gösterilmektedir."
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
            "- **Modül 1 (AHP + TOPSIS):** Saaty ölçekli ikili karşılaştırma matrisi ile kriter "
            "ağırlıkları ve tutarlılık oranı ($CR < 0,10$) hesaplanır; TOPSIS yakınlık skoru ($C^*$) "
            "ve Ekolojik Değer × İnsan Baskısı 4-kadran sınıflandırması üretilir.\n"
            "- **Modül 2 (Eco-Mooring MCLP):** PuLP/CBC karma-tamsayılı programlama ile bütçe (TL), "
            "maksimum şamandıra sayısı ($K_{\\max}$), kapsama yarıçapı ($R_{\\text{kapsama}}$) ve "
            "minimum ara mesafe ($d_{\\min}$) kısıtları altında korunan talep maksimize edilir.\n"
            "- **Modül 3 (Portföy & Pareto):** 0-1 Sırt Çantası (Knapsack) modeli, bölgesel-tür "
            "tekilliği ve izleme-restorasyon önkoşulları altında çalıştırılır; 2 adımlı "
            "leksikografik $\\varepsilon$-kısıt yöntemi ile baskın olmayan Pareto sınırı çıkarılır."
        ),
        # Tabs
        "tab_mcdm": "Modül 1: Önceliklendirme (MCDM)",
        "tab_mooring": "Modül 2: Eco-Mooring Yerleşimi (MCLP)",
        "tab_portfolio": "Modül 3: Restorasyon Portföyü & Pareto",
        # Tab 1: MCDM
        "mcdm_header": "İstasyon Bazlı Çok Kriterli Koruma Önceliklendirmesi",
        "mcdm_controls_title": "AHP Senaryo ve Kriter Ağırlık Kontrolleri",
        "mcdm_preset_label": "Ön Tanımlı AHP Senaryosu",
        "mcdm_preset_help": "Senaryo seçimi 4 kriter kaydırıcısını AHP özvektör ağırlıklarıyla günceller.",
        "mcdm_sliders_caption": "Kriter Ağırlık Kaydırıcıları (anlık olarak toplam %100'e normalize edilir)",
        "mcdm_norm_weight": "Normalize ağırlık: %{pct}",
        "mcdm_zero_weight_warn": "Tüm ağırlıklar sıfır olduğu için eşit ağırlıklar (%25) uygulandı.",
        "mcdm_cr_panel_title": "AHP Tutarlılık Göstergesi",
        "mcdm_cr_consistent": "Tutarlı (CR < 0,10)",
        "mcdm_cr_inconsistent": "Tutarsız (CR ≥ 0,10)",
        "mcdm_cr_manual_note": "Kaydırıcılar elle değiştirildi; seçili senaryonun referans AHP tutarlılığı gösteriliyor.",
        "mcdm_cr_metrics": "CR: {cr} | CI: {ci} | λ_max: {lmax}",
        "mcdm_kpi_stations": "Toplam İstasyon",
        "mcdm_kpi_critical": "Acil Müdahale Sınıfı",
        "mcdm_kpi_absolute": "Mutlak Koruma Sınıfı",
        "mcdm_kpi_pinna_carbon": "Toplam Pina / Mavi Karbon",
        "mcdm_kpi_stations_sub": "9 pilot bölgede izlenen",
        "mcdm_kpi_critical_sub": "Yüksek değer + yüksek baskı",
        "mcdm_kpi_absolute_sub": "Yüksek değer + düşük baskı",
        "mcdm_kpi_carbon_sub": "{carbon} tCO₂/yıl tutulum",
        "mcdm_map_title": "Mekansal Habitat ve Koruma Sınıfı Haritası",
        "mcdm_quadrant_title": "Ekolojik Değer × İnsan Baskısı (4 Kadran)",
        "mcdm_axis_eco": "Ekolojik Değer Skoru (TOPSIS)",
        "mcdm_axis_pressure": "İnsan / Demirleme Baskısı Skoru",
        "mcdm_quad_critical": "Acil Müdahale",
        "mcdm_quad_absolute": "Mutlak Koruma",
        "mcdm_quad_high": "Yüksek Koruma",
        "mcdm_quad_restoration": "Restorasyon Önceliği",
        "mcdm_table_title": "İstasyon Öncelik Sıralaması ve Skorlar",
        "mcdm_sensitivity_title": "Ağırlık Duyarlılık ve Sıralama Kararlılığı Analizi",
        "mcdm_sensitivity_criterion_label": "Duyarlılık İçin Taranacak Kriter",
        "mcdm_sensitivity_chart_title": "Kriter Ağırlığı Değişimine Göre Öncelik Skoru (İlk 8 İstasyon)",
        "mcdm_sensitivity_axis_x": "Hedef Kriter Ağırlığı",
        "mcdm_sensitivity_axis_y": "TOPSIS Öncelik Skoru (C*)",
        "mcdm_sensitivity_current_weight": "Mevcut Ağırlık ({pct}%)",
        "mcdm_stability_table_title": "Sıralama Kararlılığı Özeti (Ağırlık Taraması Boyunca)",
        # Tab 2: Eco-Mooring
        "mooring_header": "Eco-Mooring (Mapa-Şamandıra) Maksimum Kapsama Optimizasyonu",
        "mooring_controls_title": "MCLP Optimizasyon Parametreleri",
        "mooring_budget_label": "Yatırım Bütçesi (TL)",
        "mooring_kmax_label": "Maksimum Şamandıra Sayısı (K_max)",
        "mooring_radius_label": "Koruma Kapsama Yarıçapı R_kapsama (m)",
        "mooring_spacing_label": "Minimum Şamandıralar Arası Mesafe d_min (m)",
        "mooring_weight_mode_label": "Talep Ağırlıklandırma Modu",
        "mooring_mcdm_link_note": "Talep ağırlıkları Modül 1'de hesaplanan güncel TOPSIS öncelik skorlarından beslenmektedir.",
        "mooring_kpi_pinna": "Korunan Pina Bireyi",
        "mooring_kpi_pinna_sub": "Toplamın %{pct}'i ({total} içinde)",
        "mooring_kpi_filtration": "Korunan Filtrasyon Hacmi",
        "mooring_kpi_filtration_sub": "54,75 m³/yıl × korunan birey",
        "mooring_kpi_prevented_loss": "Önlenen Yıllık Pina Kaybı",
        "mooring_kpi_prevented_sub": "Önlenen kayıp filtrasyon: {filt} m³/yıl",
        "mooring_kpi_stations": "Kapsanan İstasyon",
        "mooring_kpi_stations_sub": "Kapsama oranı: %{pct}",
        "mooring_kpi_buoys": "Seçilen Şamandıra",
        "mooring_kpi_buoys_sub": "Toplam tekne kapasitesi: {cap} tekne",
        "mooring_kpi_cost": "Toplam Kurulum Maliyeti",
        "mooring_kpi_cost_sub": "Bütçe kullanımı: %{pct}",
        "mooring_kpi_carbon": "Korunan Mavi Karbon",
        "mooring_kpi_carbon_sub": "{area} m² deniz çayırı alanı",
        "mooring_kpi_conflicts": "Çakışan Aday Çifti (d_min)",
        "mooring_kpi_conflicts_sub": "Çözüm süresi: {sec} sn ({status})",
        "mooring_map_title": "Seçilen Eco-Mooring Şamandıraları ve Koruma Çemberleri",
        "mooring_selected_table_title": "Seçilen Eco-Mooring Noktaları",
        "mooring_empty_selection": "Mevcut bütçe veya kısıtlar altında seçilebilecek uygun eco-mooring noktası bulunamadı.",
        "mooring_coverage_expander": "Tüm İstasyonların Kapsama Detayları ({covered}/{total})",
        # Tab 3: Portfolio & Pareto
        "portfolio_header": "Çok Amaçlı Restorasyon Portföyü ve Pareto Sınırı",
        "portfolio_controls_title": "Portföy Optimizasyonu ve Tercih Kontrolleri",
        "portfolio_budget_label": "Program Bütçesi (TL)",
        "portfolio_lambda_label": "Pina Koruma Ağırlığı (λ_pina)",
        "portfolio_lambda_help": "1,0 = tamamen Pina nobilis odaklı; 0,0 = tamamen Mavi Karbon odaklı.",
        "portfolio_prereq_label": "Önkoşul Kısıtını Uygula (Restorasyon → İzleme)",
        "portfolio_exclusivity_label": "Bölge + Tür Başına Tek Paket Kısıtı",
        "portfolio_kpi_cost": "Seçilen Portföy Maliyeti",
        "portfolio_kpi_cost_sub": "Kullanım: %{pct} | Kalan: {rem}",
        "portfolio_kpi_pinna": "Korunan Pina Bireyi",
        "portfolio_kpi_pinna_sub": "Filtrasyon: {filt} m³/yıl",
        "portfolio_kpi_carbon": "Mavi Karbon Tutulumu",
        "portfolio_kpi_carbon_sub": "Normalize karbon skoru: {score}",
        "portfolio_kpi_packages": "Seçilen Paket / Bölge",
        "portfolio_kpi_packages_sub": "Bileşik skor: {score} ({sec} sn)",
        "portfolio_pareto_title": "Pareto Sınırı: Korunan Pina vs. Mavi Karbon",
        "portfolio_pareto_frontier_trace": "Baskın Olmayan Pareto Sınırı (ε-kısıt)",
        "portfolio_pareto_selected_trace": "Seçili Portföy (λ_pina = {lam})",
        "portfolio_pareto_axis_x": "Mavi Karbon Tutulumu (tCO₂/yıl)",
        "portfolio_pareto_axis_y": "Korunan Pina Bireyi (adet)",
        "portfolio_budget_curve_title": "Bütçe vs. Ekolojik Etki Duyarlılık Eğrisi",
        "portfolio_budget_axis_x": "Bütçe (Milyon TL)",
        "portfolio_budget_axis_y1": "Korunan Pina Bireyi",
        "portfolio_budget_axis_y2": "Mavi Karbon (tCO₂/yıl)",
        "portfolio_budget_current_line": "Seçili Bütçe ({budget})",
        "portfolio_breakdown_type_title": "Müdahale Türüne Göre Maliyet Kırılımı (TL)",
        "portfolio_breakdown_region_title": "Bölgelere Göre Maliyet Kırılımı (TL)",
        "portfolio_empty_selection": "Mevcut bütçe (0 TL veya en ucuz paketin altında) ile seçilebilecek paket bulunamadı.",
        "portfolio_selected_table_title": "Seçilen Müdahale Paketleri",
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
        "col_pressure_idx": "Demirleme Baskısı",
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
        "col_n_covered": "Kapsanan İstasyon Sayısı",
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
        "map_habitat_id": "Habitat ID",
        "map_risk_level": "Demirleme Riski",
        # Domain enums: regions (9)
        "region_erdek_bay": "Erdek Körfezi",
        "region_kapidag_peninsula": "Kapıdağ Yarımadası",
        "region_marmara_island": "Marmara Adası",
        "region_avsa_island": "Avşa Adası",
        "region_pasalimani_island": "Paşalimanı Adası",
        "region_tuzla_coast": "Tuzla Kıyısı",
        "region_princes_islands": "Adalar (Prens Adaları)",
        "region_armutlu_gemlik": "Armutlu / Gemlik",
        "region_canakkale_transition": "Çanakkale Geçiş Bölgesi",
        # Domain enums: conservation classes (4)
        "class_critical_intervention": "Acil Müdahale",
        "class_absolute_protection": "Mutlak Koruma",
        "class_high_protection": "Yüksek Koruma",
        "class_restoration_priority": "Restorasyon Önceliği",
        # Domain enums: seagrass species (4)
        "seagrass_posidonia_oceanica": "Posidonia oceanica",
        "seagrass_cymodocea_nodosa": "Cymodocea nodosa",
        "seagrass_mixed_seagrass": "Karışık Deniz Çayırı",
        "seagrass_bare_sand": "Çıplak Kum / Zostera Dışı",
        # Domain enums: risk levels (4)
        "risk_low": "Düşük",
        "risk_medium": "Orta",
        "risk_high": "Yüksek",
        "risk_critical": "Kritik",
        # Domain enums: intervention types (4)
        "intervention_eco_mooring": "Eco-Mooring (Mapa-Şamandıra)",
        "intervention_monitoring": "Bilimsel İzleme (PINA-İZ / ÇAYIR-İZ)",
        "intervention_seagrass_restoration": "Deniz Çayırı Restorasyonu",
        "intervention_awareness": "Kıyı Farkındalık ve Marina Eğitimi",
        # Domain enums: scale tiers (2)
        "tier_standard": "Standart",
        "tier_expanded": "Genişletilmiş",
        # Domain enums: MCDM criteria (4)
        "criterion_habitat_area_continuity": "Deniz Çayırı Alanı & Süreklilik",
        "criterion_juvenile_ratio": "Jüvenil Pina Oranı",
        "criterion_blue_carbon": "Mavi Karbon Kapasitesi",
        "criterion_anchoring_pressure": "Demirleme & İnsan Baskısı",
        # Domain enums: AHP presets (4 + custom)
        "preset_balanced": "Dengeli Koruma (Balanced)",
        "preset_ecological_refuge": "Ekolojik Sığınak Öncelikli",
        "preset_urgent_threat": "Acil Demirleme Tehdidi Odaklı",
        "preset_blue_carbon_focus": "Mavi Karbon Odaklı",
        "preset_custom": "Özel Ağırlıklar",
        # Domain enums: MCLP weight modes (3)
        "weight_mode_risk_weighted_pinna": "Risk Ağırlıklı Pina (Pina × Ölüm Riski)",
        "weight_mode_pinna_count": "Toplam Pina Birey Sayısı",
        "weight_mode_mcdm_priority": "Modül 1 MCDM Öncelik Skoru",
        # Domain enums: unit cost items (6)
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
        # App shell & sidebar
        "app_title": "Marmara Blue-DSS",
        "app_subtitle": "Sea of Marmara *Pinna nobilis* & Seagrass Conservation Decision Support System",
        "sidebar_brand_caption": "Sea of Marmara Ecological Decision Support Prototype",
        "sidebar_lang_label": "Dil / Language",
        "sidebar_lang_tr": "Türkçe (TR)",
        "sidebar_lang_en": "English (EN)",
        "sidebar_dataset_header": "Dataset Overview",
        "sidebar_stations_count": "Monitoring Stations",
        "sidebar_candidates_count": "Eco-Mooring Candidates",
        "sidebar_interventions_count": "Intervention Packages",
        "sidebar_total_pinna": "Total Pinna Individuals",
        "sidebar_scope_header": "Ecological Scope & Calibration",
        "sidebar_scope_body": (
            "Calibrated across 9 pilot regions and 32 coastal stations spanning Erdek Bay, "
            "Kapidag Peninsula, Marmara Islands, Tuzla micro-pockets, Princes' Islands, "
            "Armutlu/Gemlik, and the Canakkale transition corridor."
        ),
        "sidebar_workflow_header": "Module Pipeline",
        "sidebar_workflow_body": (
            "1) AHP + TOPSIS station prioritization\n"
            "2) MCLP eco-mooring buoy placement\n"
            "3) Multi-objective portfolio & Pareto optimization"
        ),
        # Banner & methodology expander
        "banner_title": "Synthetic Simulation Prototype Grounded in Scientific Parameters",
        "banner_body": (
            "This decision support system operates on synthetic spatial and operational datasets "
            "calibrated to peer-reviewed Sea of Marmara literature (e.g., ~150 L/day ≈ 54.75 m³/yr "
            "filtration per individual, ~0.57 Erdek Bay juvenile ratio, ~84.4% Pinna share in "
            "seagrass meadows, and 50–100 m² Tuzla Cymodocea nodosa micro-pockets). Field validation "
            "is required prior to real-world deployment decisions."
        ),
        "methodology_expander_title": "Methodology, Scientific Parameters & Unit Cost Assumptions (TL)",
        "methodology_unit_cost_heading": "Unit Cost Assumptions Table (TL)",
        "methodology_eur_scale_note": (
            "Reference scale note: All optimization models and cost figures are denominated in "
            "Turkish Lira (TL); approximate EUR equivalents are shown for international readers "
            "using the reference rate 1 EUR ≈ {rate} TL (`APPROX_EUR_TO_TL`)."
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
            "- **Module 1 (AHP + TOPSIS):** Saaty pairwise comparison eigenvector weights and "
            "Consistency Ratio ($CR < 0.10$) feed TOPSIS relative closeness ($C^*$) and the "
            "Ecological Value × Human Pressure 4-class zoning framework.\n"
            "- **Module 2 (Eco-Mooring MCLP):** PuLP/CBC mixed-integer linear programming maximizes "
            "covered station demand under budget (TL), buoy cardinality ($K_{\\max}$), coverage radius "
            "($R_{\\text{coverage}}$), and pairwise minimum-spacing ($d_{\\min}$) constraints.\n"
            "- **Module 3 (Portfolio & Pareto):** 0-1 Knapsack optimization with region-type "
            "exclusivity and monitoring-before-restoration prerequisites; 2-step lexicographic "
            "$\\varepsilon$-constraint optimization extracts the non-dominated Pareto frontier."
        ),
        # Tabs
        "tab_mcdm": "Module 1: Prioritization (MCDM)",
        "tab_mooring": "Module 2: Eco-Mooring Placement (MCLP)",
        "tab_portfolio": "Module 3: Restoration Portfolio & Pareto",
        # Tab 1: MCDM
        "mcdm_header": "Station-Level Multi-Criteria Conservation Prioritization",
        "mcdm_controls_title": "AHP Scenarios & Criterion Weight Controls",
        "mcdm_preset_label": "Predefined AHP Scenario",
        "mcdm_preset_help": "Selecting a scenario updates all 4 criterion sliders to the AHP eigenvector weights.",
        "mcdm_sliders_caption": "Criterion Weight Sliders (automatically normalized to 100%)",
        "mcdm_norm_weight": "Normalized weight: {pct}%",
        "mcdm_zero_weight_warn": "All weights were set to zero; falling back to equal weights (25% each).",
        "mcdm_cr_panel_title": "AHP Consistency Indicator",
        "mcdm_cr_consistent": "Consistent (CR < 0.10)",
        "mcdm_cr_inconsistent": "Inconsistent (CR ≥ 0.10)",
        "mcdm_cr_manual_note": "Sliders adjusted manually; displaying reference AHP consistency of the selected preset.",
        "mcdm_cr_metrics": "CR: {cr} | CI: {ci} | λ_max: {lmax}",
        "mcdm_kpi_stations": "Total Stations",
        "mcdm_kpi_critical": "Critical Intervention",
        "mcdm_kpi_absolute": "Absolute Protection",
        "mcdm_kpi_pinna_carbon": "Total Pinna / Blue Carbon",
        "mcdm_kpi_stations_sub": "Monitored across 9 pilot regions",
        "mcdm_kpi_critical_sub": "High value + high anchoring pressure",
        "mcdm_kpi_absolute_sub": "High value + low anchoring pressure",
        "mcdm_kpi_carbon_sub": "{carbon} tCO₂/yr sequestration",
        "mcdm_map_title": "Spatial Habitat & Conservation Class Map",
        "mcdm_quadrant_title": "Ecological Value × Human Pressure (4 Quadrants)",
        "mcdm_axis_eco": "Ecological Value Score (TOPSIS)",
        "mcdm_axis_pressure": "Human / Anchoring Pressure Score",
        "mcdm_quad_critical": "Critical Intervention",
        "mcdm_quad_absolute": "Absolute Protection",
        "mcdm_quad_high": "High Protection",
        "mcdm_quad_restoration": "Restoration Priority",
        "mcdm_table_title": "Station Priority Ranking & Scores",
        "mcdm_sensitivity_title": "Weight Sensitivity & Rank Stability Analysis",
        "mcdm_sensitivity_criterion_label": "Target Criterion for Sensitivity Sweep",
        "mcdm_sensitivity_chart_title": "Priority Score Trajectory Across Criterion Weight (Top 8 Stations)",
        "mcdm_sensitivity_axis_x": "Target Criterion Weight",
        "mcdm_sensitivity_axis_y": "TOPSIS Priority Score (C*)",
        "mcdm_sensitivity_current_weight": "Current Weight ({pct}%)",
        "mcdm_stability_table_title": "Rank Stability Summary (Across Weight Sweep)",
        # Tab 2: Eco-Mooring
        "mooring_header": "Eco-Mooring Maximal Covering Location Optimization (MCLP)",
        "mooring_controls_title": "MCLP Optimization Parameters",
        "mooring_budget_label": "Deployment Budget (TL)",
        "mooring_kmax_label": "Maximum Buoys (K_max)",
        "mooring_radius_label": "Protection Coverage Radius R_coverage (m)",
        "mooring_spacing_label": "Minimum Inter-Buoy Spacing d_min (m)",
        "mooring_weight_mode_label": "Demand Weighting Mode",
        "mooring_mcdm_link_note": "Demand weights are directly fed by Module 1's live TOPSIS priority scores.",
        "mooring_kpi_pinna": "Protected Pinna Individuals",
        "mooring_kpi_pinna_sub": "{pct}% of total ({total} overall)",
        "mooring_kpi_filtration": "Protected Filtration Volume",
        "mooring_kpi_filtration_sub": "54.75 m³/yr × protected individuals",
        "mooring_kpi_prevented_loss": "Prevented Annual Pinna Loss",
        "mooring_kpi_prevented_sub": "Prevented loss filtration: {filt} m³/yr",
        "mooring_kpi_stations": "Covered Stations",
        "mooring_kpi_stations_sub": "Station coverage: {pct}%",
        "mooring_kpi_buoys": "Selected Buoys",
        "mooring_kpi_buoys_sub": "Total boat capacity: {cap} boats",
        "mooring_kpi_cost": "Total Installation Cost",
        "mooring_kpi_cost_sub": "Budget utilization: {pct}%",
        "mooring_kpi_carbon": "Protected Blue Carbon",
        "mooring_kpi_carbon_sub": "{area} m² seagrass protected",
        "mooring_kpi_conflicts": "Spacing Conflict Pairs (d_min)",
        "mooring_kpi_conflicts_sub": "Solve time: {sec} s ({status})",
        "mooring_map_title": "Selected Eco-Mooring Buoys & Protection Coverage Circles",
        "mooring_selected_table_title": "Selected Eco-Mooring Sites",
        "mooring_empty_selection": "No feasible eco-mooring sites can be selected under the current budget or constraints.",
        "mooring_coverage_expander": "Station-by-Station Coverage Details ({covered}/{total})",
        # Tab 3: Portfolio & Pareto
        "portfolio_header": "Multi-Objective Restoration Portfolio & Pareto Frontier",
        "portfolio_controls_title": "Portfolio Optimization & Preference Controls",
        "portfolio_budget_label": "Program Budget (TL)",
        "portfolio_lambda_label": "Pinna Protection Weight (λ_pinna)",
        "portfolio_lambda_help": "1.0 = purely Pinna nobilis focused; 0.0 = purely Blue Carbon focused.",
        "portfolio_prereq_label": "Enforce Prerequisites (Restoration → Monitoring)",
        "portfolio_exclusivity_label": "Enforce Single Package per Region & Type",
        "portfolio_kpi_cost": "Selected Portfolio Cost",
        "portfolio_kpi_cost_sub": "Utilization: {pct}% | Remaining: {rem}",
        "portfolio_kpi_pinna": "Protected Pinna Individuals",
        "portfolio_kpi_pinna_sub": "Filtration: {filt} m³/yr",
        "portfolio_kpi_carbon": "Blue Carbon Sequestration",
        "portfolio_kpi_carbon_sub": "Normalized carbon score: {score}",
        "portfolio_kpi_packages": "Selected Packages / Regions",
        "portfolio_kpi_packages_sub": "Composite score: {score} ({sec} s)",
        "portfolio_pareto_title": "Pareto Frontier: Protected Pinna vs. Blue Carbon",
        "portfolio_pareto_frontier_trace": "Non-Dominated Pareto Frontier (ε-constraint)",
        "portfolio_pareto_selected_trace": "Selected Portfolio (λ_pinna = {lam})",
        "portfolio_pareto_axis_x": "Blue Carbon Sequestration (tCO₂/yr)",
        "portfolio_pareto_axis_y": "Protected Pinna Individuals (count)",
        "portfolio_budget_curve_title": "Budget vs. Ecological Impact Sensitivity Curve",
        "portfolio_budget_axis_x": "Budget (Million TL)",
        "portfolio_budget_axis_y1": "Protected Pinna Individuals",
        "portfolio_budget_axis_y2": "Blue Carbon (tCO₂/yr)",
        "portfolio_budget_current_line": "Selected Budget ({budget})",
        "portfolio_breakdown_type_title": "Cost Breakdown by Intervention Type (TL)",
        "portfolio_breakdown_region_title": "Cost Breakdown by Region (TL)",
        "portfolio_empty_selection": "No intervention packages can be funded under the current budget.",
        "portfolio_selected_table_title": "Selected Intervention Packages",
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
        "col_pressure_idx": "Anchoring Pressure",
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
        "col_n_covered": "Covered Stations Count",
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
        "map_habitat_id": "Habitat ID",
        "map_risk_level": "Anchoring Risk",
        # Domain enums: regions (9)
        "region_erdek_bay": "Erdek Bay",
        "region_kapidag_peninsula": "Kapidag Peninsula",
        "region_marmara_island": "Marmara Island",
        "region_avsa_island": "Avsa Island",
        "region_pasalimani_island": "Pasalimani Island",
        "region_tuzla_coast": "Tuzla Coast",
        "region_princes_islands": "Princes' Islands",
        "region_armutlu_gemlik": "Armutlu / Gemlik",
        "region_canakkale_transition": "Canakkale Transition Zone",
        # Domain enums: conservation classes (4)
        "class_critical_intervention": "Critical Intervention",
        "class_absolute_protection": "Absolute Protection",
        "class_high_protection": "High Protection",
        "class_restoration_priority": "Restoration Priority",
        # Domain enums: seagrass species (4)
        "seagrass_posidonia_oceanica": "Posidonia oceanica",
        "seagrass_cymodocea_nodosa": "Cymodocea nodosa",
        "seagrass_mixed_seagrass": "Mixed Seagrass",
        "seagrass_bare_sand": "Bare Sand",
        # Domain enums: risk levels (4)
        "risk_low": "Low",
        "risk_medium": "Medium",
        "risk_high": "High",
        "risk_critical": "Critical",
        # Domain enums: intervention types (4)
        "intervention_eco_mooring": "Eco-Mooring",
        "intervention_monitoring": "Scientific Monitoring (PINA-IZ / CAYIR-IZ)",
        "intervention_seagrass_restoration": "Seagrass Restoration",
        "intervention_awareness": "Coastal Awareness & Marina Outreach",
        # Domain enums: scale tiers (2)
        "tier_standard": "Standard",
        "tier_expanded": "Expanded",
        # Domain enums: MCDM criteria (4)
        "criterion_habitat_area_continuity": "Seagrass Area & Continuity",
        "criterion_juvenile_ratio": "Juvenile Pinna Ratio",
        "criterion_blue_carbon": "Blue Carbon Capacity",
        "criterion_anchoring_pressure": "Anchoring & Human Pressure",
        # Domain enums: AHP presets (4 + custom)
        "preset_balanced": "Balanced Conservation",
        "preset_ecological_refuge": "Ecological Refuge Focus",
        "preset_urgent_threat": "Urgent Anchoring Threat",
        "preset_blue_carbon_focus": "Blue Carbon Focus",
        "preset_custom": "Custom Weights",
        # Domain enums: MCLP weight modes (3)
        "weight_mode_risk_weighted_pinna": "Risk-Weighted Pinna (Count × Mortality Risk)",
        "weight_mode_pinna_count": "Total Pinna Count",
        "weight_mode_mcdm_priority": "Module 1 MCDM Priority Score",
        # Domain enums: unit cost items (6)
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
