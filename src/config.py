"""Central scientific constants, calibration targets, and unit cost assumptions.

All cost values are denominated in Turkish Lira (TL), with an approximate EUR
reference conversion rate for international readers.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
SYNTHETIC_DATA_DIR: Path = PROJECT_ROOT / "data" / "synthetic"

DEFAULT_SEED: int = 42
# Approximate December 2026 reference exchange rate (1 EUR ~= 55.5 TL) for international readers.
APPROX_EUR_TO_TL: float = 55.5


@dataclass(frozen=True)
class ScientificConstants:
    """Domain-calibrated ecological parameters for the Sea of Marmara."""

    pinna_filtration_l_per_hour: float = 6.0
    pinna_filtration_l_per_day: float = 150.0
    pinna_filtration_m3_per_year: float = 54.75  # 150 L/day * 365 / 1000
    seagrass_max_depth_m: float = 8.5
    target_seagrass_pinna_share: float = 0.844
    erdek_target_juvenile_ratio: float = 0.57
    erdek_tagged_baseline: int = 330
    tuzla_pocket_min_m2: float = 50.0
    tuzla_pocket_max_m2: float = 100.0
    max_anthropogenic_mortality_risk: float = 0.30
    marmara_ref_lat: float = 40.6
    marmara_ref_lon: float = 28.0
    marmara_lat_bounds: tuple[float, float] = (40.25, 41.05)
    marmara_lon_bounds: tuple[float, float] = (26.50, 29.50)


SCIENTIFIC_CONSTANTS = ScientificConstants()

BLUE_CARBON_RATES_TCO2_PER_HA_YR: dict[str, float] = {
    "posidonia_oceanica": 5.5,
    "cymodocea_nodosa": 2.8,
    "mixed_seagrass": 4.2,
    "bare_sand": 0.05,
}

VALID_REGIONS: tuple[str, ...] = (
    "erdek_bay",
    "kapidag_peninsula",
    "marmara_island",
    "avsa_island",
    "pasalimani_island",
    "tuzla_coast",
    "princes_islands",
    "armutlu_gemlik",
    "canakkale_transition",
)

VALID_SEAGRASS_TYPES: tuple[str, ...] = (
    "posidonia_oceanica",
    "cymodocea_nodosa",
    "mixed_seagrass",
    "bare_sand",
)

VALID_RISK_LEVELS: tuple[str, ...] = (
    "low",
    "medium",
    "high",
    "critical",
)

VALID_INTERVENTION_TYPES: tuple[str, ...] = (
    "eco_mooring",
    "monitoring",
    "seagrass_restoration",
    "awareness",
)

VALID_SCALE_TIERS: tuple[str, ...] = (
    "standard",
    "expanded",
)


@dataclass(frozen=True)
class UnitCostAssumption:
    """Transparent unit cost assumption in TL with approximate EUR conversion."""

    code: str
    unit_cost_tl: float
    unit_label_en: str
    unit_label_tr: str
    notes_en: str
    notes_tr: str

    @property
    def approx_eur(self) -> float:
        """Return approximate cost in EUR using APPROX_EUR_TO_TL."""
        return round(self.unit_cost_tl / APPROX_EUR_TO_TL, 0)


UNIT_COST_ASSUMPTIONS: tuple[UnitCostAssumption, ...] = (
    UnitCostAssumption(
        code="eco_mooring_unit",
        unit_cost_tl=220_000.0,
        unit_label_en="Single eco-mooring buoy (baseline)",
        unit_label_tr="Tekil eco-mooring (mapa-samandira) birimi",
        notes_en="Helical-anchor mooring buoy; varies ~195k-295k TL by depth and substrate.",
        notes_tr="Helisel ankrajli mapa-samandira; derinlige gore ~195-295 bin TL arasinda degisir.",
    ),
    UnitCostAssumption(
        code="eco_mooring_standard",
        unit_cost_tl=920_000.0,
        unit_label_en="Eco-mooring package (standard)",
        unit_label_tr="Eco-mooring paketi (standart)",
        notes_en="4 eco-mooring buoys + coastal no-anchor signage.",
        notes_tr="4 adet eco-mooring samandirasi + kiyi demirleme yasagi tabelalari.",
    ),
    UnitCostAssumption(
        code="eco_mooring_expanded",
        unit_cost_tl=1_720_000.0,
        unit_label_en="Eco-mooring package (expanded)",
        unit_label_tr="Eco-mooring paketi (genisletilmis)",
        notes_en="8 eco-mooring buoys + acoustic/surface boundary markers.",
        notes_tr="8 adet eco-mooring samandirasi + akustik/yuzey sinir isaretleyicileri.",
    ),
    UnitCostAssumption(
        code="monitoring",
        unit_cost_tl=420_000.0,
        unit_label_en="PINA-IZ / CAYIR-IZ monitoring station",
        unit_label_tr="PINA-IZ / CAYIR-IZ izleme istasyonu",
        notes_en="Scientific diving, individual tagging, and 12-month transect surveys.",
        notes_tr="Bilimsel dalis, birey markalama ve 12 aylik transekt izleme calismasi.",
    ),
    UnitCostAssumption(
        code="seagrass_restoration",
        unit_cost_tl=880_000.0,
        unit_label_en="Seagrass restoration package",
        unit_label_tr="Deniz cayiri restorasyon paketi",
        notes_en="Transplantation frames, sediment stabilization, and 24-month follow-up.",
        notes_tr="Transplantasyon cerceveleri, sediment stabilizasyonu ve 24 aylik takip.",
    ),
    UnitCostAssumption(
        code="awareness",
        unit_cost_tl=220_000.0,
        unit_label_en="Coastal awareness & marina outreach",
        unit_label_tr="Kiyi farkindalik ve marina egitimi",
        notes_en="Marina/fisher workshops, digital anchoring map, and coastal boards.",
        notes_tr="Marina/balikci atolyeleri, dijital demirleme haritasi ve bilgilendirme panolari.",
    ),
)
