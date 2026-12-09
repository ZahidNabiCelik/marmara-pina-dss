# Marmara Pina DSS

**Bilingual (`TR | EN`) geospatial decision support and mathematical optimization system for *Pinna nobilis* and seagrass meadow conservation in the Sea of Marmara.**

🇹🇷 Türkçe dokümantasyon için: [README.tr.md](README.tr.md)

[![Live Demo](https://img.shields.io/badge/Streamlit_Cloud-Live_Demo-0D9488?style=flat-square&logo=streamlit&logoColor=white)](https://marmara-pina-dss.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.50%2B-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![PuLP CBC](https://img.shields.io/badge/Solver-PuLP_%2F_CBC-0F4C81?style=flat-square)](https://coin-or.github.io/pulp/)
[![Folium](https://img.shields.io/badge/GIS-Folium_%2B_Shapely-77B829?style=flat-square)](https://python-visualization.github.io/folium/)
[![Plotly](https://img.shields.io/badge/Charts-Plotly-3F4F75?style=flat-square&logo=plotly&logoColor=white)](https://plotly.com/python/)
[![pytest](https://img.shields.io/badge/Tests-46_passing-16A34A?style=flat-square&logo=pytest&logoColor=white)](tests/)
[![License: MIT](https://img.shields.io/badge/License-MIT-64748B?style=flat-square)](LICENSE)

**Live Application:** [https://marmara-pina-dss.streamlit.app/](https://marmara-pina-dss.streamlit.app/)

---

## Project Purpose & Problem Definition

The Sea of Marmara acts as one of the most critical refuges for the critically endangered noble pen shell (*Pinna nobilis*) alongside coastal seagrass meadows (*Posidonia oceanica* and *Cymodocea nodosa*). Conservation planners face a recurring spatial and budgetary trade-off:

- **Ecological Value:** Dense *P. nobilis* beds, active juvenile recruitment zones, continuous seagrass habitats, and high blue carbon sequestration capacity.
- **Anthropogenic & Anchoring Pressure:** Recreational and small-craft anchoring scars seagrass meadows, fragments benthic continuity, and introduces up to **30% annual anthropogenic mortality risk** to exposed *P. nobilis* individuals.

**Marmara Pina DSS** bridges marine spatial planning, multi-criteria decision making (MCDM), and exact mixed-integer linear programming (MILP) in a zero-sidebar, lazy-rendered split-screen Streamlit cockpit:

1. **Prioritize** monitoring stations into actionable conservation classes (**AHP + TOPSIS**).
2. **Place** helical-anchor eco-mooring buoys to protect high-risk beds without anchor-swing conflicts (**MCLP + $d_{\min}$ Spacing**).
3. **Allocate** regional conservation and restoration budgets along the true non-dominated trade-off frontier (**Multi-Objective 0–1 Knapsack + Exact $\varepsilon$-Constraint Pareto**).

All geospatial computations run via great-circle **Haversine** distances and a Sea of Marmara local tangent-plane metric projection (`src/geo/spatial.py`) with **Shapely**, avoiding heavy native GDAL/pyproj dependencies for reliable cloud deployment.

---

## Technical & Mathematical Summary of the 3 Modules

### Module 1 — Conservation Priority (`src/models/mcdm.py`)

Scores 32 coastal monitoring stations across four criteria ($j \in \{1,2,3,4\}$):

1. **Seagrass Area & Habitat Continuity** ($0.5 \cdot \text{norm}(\ln(1 + A_i)) + 0.5 \cdot C_{\text{cont},i}$, scaled to $0\text{–}100$)
2. **Juvenile *Pinna nobilis* Ratio** (age structure / recruitment indicator)
3. **Blue Carbon Sequestration Capacity** ($\text{tCO}_2/\text{yr}$)
4. **Anchoring & Anthropogenic Pressure** (coastal pressure index, $0\text{–}100$)

#### Analytic Hierarchy Process (AHP)

Users can select one of four calibrated presets (`Balanced Conservation`, `Ecological Refuge`, `Urgent Threat`, `Blue Carbon Focus`) or tune custom normalized sliders. Pairwise priority weights $\mathbf{w}$ are extracted from the principal eigenvector of the $4 \times 4$ reciprocal matrix $\mathbf{A}$ and validated with Saaty's Consistency Ratio ($RI_4 = 0.90$):

$$\mathbf{A}\mathbf{w} = \lambda_{\max}\mathbf{w}, \qquad CI = \frac{\lambda_{\max} - n}{n - 1}, \qquad CR = \frac{CI}{RI_n} < 0.10$$

#### TOPSIS Ranking & 4 Conservation Classes

After vector normalization $r_{ij} = x_{ij} / \sqrt{\sum_k x_{kj}^2}$ and weighting $v_{ij} = w_j r_{ij}$, stations are ranked by relative closeness to the positive ideal ($v^+$) and negative ideal ($v^-$) solutions:

$$C_i^* = \frac{D_i^-}{D_i^+ + D_i^-} \in [0, 1], \qquad D_i^{\pm} = \sqrt{\sum_{j=1}^{4} \left(v_{ij} - v_j^{\pm}\right)^2}$$

To separate intrinsic ecological value from human threat, a 3-criterion ecological TOPSIS score $E_i \in [0, 1]$ and normalized pressure score $P_i \in [0, 1]$ map each station into four conservation classes using $e_{\text{high}} = 0.59$, $e_{\text{mid}} = 0.35$, and an adaptive pressure threshold $p_{\text{high}} = \text{clip}\!\left(0.55 - 0.30(w_P - 0.25),\, 0.35,\, 0.75\right)$:

| Conservation Class | Condition | Operational Meaning |
| :--- | :--- | :--- |
| **Critical Intervention** | $E_i \ge 0.59 \;\land\; P_i \ge p_{\text{high}}$ | High ecological value under severe anchoring threat; immediate buoy & enforcement action |
| **Absolute Protection** | $E_i \ge 0.59 \;\land\; P_i < p_{\text{high}}$ | High ecological refuge value; strict no-take / zero-disturbance protection |
| **High Protection** | $0.35 \le E_i < 0.59$ | Moderate-to-high ecological value; targeted monitoring and seasonal mooring management |
| **Restoration Priority** | $E_i < 0.35$ | Degraded or sparse habitat; seagrass transplantation and sediment stabilization focus |

Module 1 also includes one-at-a-time **Weight Sensitivity Analysis** across $w \in [0.05, 0.65]$ and a **Rank Stability** summary table (`min_rank`, `max_rank`, `rank_range`, `score_std`, and class shift count).

---

### Module 2 — Eco-Mooring Placement (`src/models/eco_mooring.py`)

Solves a **Maximal Covering Location Problem (MCLP)** with pairwise minimum swing-spacing conflict constraints ($d_{\min}$) to exact optimality (`gapRel = 0.0`) using **PuLP / COIN-OR CBC**.

- **Sets:** Monitoring stations $I$ ($|I| = 32$), candidate eco-mooring sites $J$ ($|J| = 76$), covering neighborhoods $N_i = \{j \in J : d(i,j) \le R_{\text{coverage}}\}$, and conflict pairs $E_{\text{conf}} = \{(j,k) \in J^2 : j < k,\; d(j,k) < d_{\min}\}$ computed via great-circle Haversine distance.
- **Decision Variables:** $x_j \in \{0, 1\}$ (install buoy at candidate $j$), $y_i \in \{0, 1\}$ (station $i$ protected within $R_{\text{coverage}}$).
- **Demand Weight Modes ($w_i$):** Risk-weighted *Pinna* ($p_i \cdot r_i$), raw *Pinna* count ($p_i$), or Module 1 TOPSIS priority score ($C_i^*$).

$$\max_{x,y} \sum_{i \in I} w_i y_i - \varepsilon_{\text{cost}} \sum_{j \in J} c_j x_j$$

subject to:

$$\begin{aligned}
y_i &\le \sum_{j \in N_i} x_j & \forall i &\in I & &\text{(station coverage)} \\
\sum_{j \in J} c_j x_j &\le B & & & &\text{(deployment budget, default } 3{,}000{,}000\text{ TL)} \\
\sum_{j \in J} x_j &\le K_{\max} & & & &\text{(maximum buoys, default } 15\text{)} \\
x_j + x_k &\le 1 & \forall (j,k) &\in E_{\text{conf}} & &\text{(minimum swing spacing, default } d_{\min} = 80\text{ m)} \\
x_j, y_i &\in \{0, 1\} & \forall j &\in J,\; i \in I & &
\end{aligned}$$

A tiny secondary penalty $\varepsilon_{\text{cost}} = (10^{-4} \min_{w_i > 0} w_i) / \sum_{j \in J} c_j$ breaks ties in favor of lower installation cost without ever sacrificing coverage optimality. Computed ecological KPIs include **Protected *Pinna* Individuals**, **Saved Filtration Capacity** ($54.75\ \text{m}^3/\text{ind./yr}$), **Prevented Annual *Pinna* Loss** ($\sum_{i \in I} p_i r_i y_i$) and its avoided filtration loss, **Protected Seagrass Area** ($\text{m}^2$), **Protected Blue Carbon** ($\text{tCO}_2/\text{yr}$), **Boat Capacity**, and active **$d_{\min}$ Conflict Pairs**.

---

### Module 3 — Conservation & Restoration Portfolio (`src/models/portfolio.py`)

Solves a **Multi-Objective 0–1 Knapsack** problem over 41 regional intervention packages ($P$) spanning 9 Marmara regions and 4 intervention types (`eco_mooring`, `monitoring`, `seagrass_restoration`, `awareness`) in `standard` and `expanded` tiers.

- **Decision Variables:** $z_p \in \{0, 1\}$ (fund package $p \in P$).
- **Objectives:**
  - Protected *Pinna nobilis* individuals: $F_1(z) = \sum_{p \in P} a_p z_p$
  - Blue carbon sequestration ($\text{tCO}_2/\text{yr}$): $F_2(z) = \sum_{p \in P} b_p z_p$

$$\begin{aligned}
\sum_{p \in P} c_p z_p &\le B & & &\text{(program budget, default } 8{,}000{,}000\text{ TL)} \\
\sum_{p \in P_{r,t}} z_p &\le 1 & \forall (r,t) & &\text{(regional-type mutual exclusivity, toggleable)} \\
z_p &\le z_{\text{req}(p)} & \forall p : \text{req}(p) \neq \emptyset & &\text{(restoration }\to\text{ monitoring prerequisite, toggleable)} \\
z_p &\in \{0, 1\} & \forall p \in P & &
\end{aligned}$$

1. **Normalized Weighted-Sum Mode ($\lambda_{\text{pinna}} \in [0, 1]$):** Normalizes $F_1(z)$ and $F_2(z)$ between lexicographic anchor bounds $[F_k^{\min}, F_k^{\max}]$ and maximizes $\lambda_{\text{pinna}} \tilde{F}_1(z) + (1 - \lambda_{\text{pinna}}) \tilde{F}_2(z) - 10^{-6} (C(z) / C_{\text{all}})$.
2. **Exact 2-Step Lexicographic $\varepsilon$-Constraint Pareto Frontier:** Sweeps carbon floors $\varepsilon$ across $[F_2^{\min}, F_2^{\max}]$. Each subproblem first maximizes $F_1(z)$ subject to $F_2(z) \ge \varepsilon$ (Step 1), then locks $F_1(z) \ge F_1^* - 10^{-6}$ while maximizing $F_2(z)$ with a minimum-cost tie-breaker (Step 2), followed by strict non-dominance filtering. Unlike pure weighted sums, this method discovers **unsupported non-convex interior Pareto portfolios**.
3. **Budget-vs-Ecological-Impact Sensitivity Curve:** Evaluates optimal composite ecological impact across an ascending budget grid under consistent global reference bounds and computes marginal impact per million TL.

---

## Application Screenshots

### Module 1 — Conservation Priority (`TR` View, Balanced AHP Scenario)
![Module 1: Conservation Priority](docs/images/01_koruma_onceligi.png)
*32 Marmara monitoring stations classified across 4 conservation zones (`CR = 0.0225 < 0.10`), interactive Folium OpenStreetMap/Esri Satellite map, 4-quadrant ecological vs. pressure analysis, and weight sensitivity.*

### Module 2 — Eco-Mooring Placement (`EN` View, Default 3,000,000 TL Budget)
![Module 2: Eco-Mooring Placement](docs/images/02_eco_mooring_placement.png)
*Optimal placement of 13 buoys (`K_max = 15`, 99.8% budget utilization, 28 boat capacity) protecting 1,453 Pinna nobilis individuals (44.8% of total), preserving 79,552 m³/yr of water filtration, and respecting 32 pairwise d_min = 80 m spacing conflicts.*

### Module 3 — Restoration Portfolio & Pareto Frontier (`EN` View, 8,000,000 TL Budget)
![Module 3: Restoration Portfolio and Pareto Frontier](docs/images/03_restoration_portfolio_pareto.png)
*True non-dominated ε-constraint Pareto frontier (Protected Pinna vs. Blue Carbon tCO₂/yr) with the active λ_pinna = 0.50 portfolio highlighted (11 packages across 4 regions, 7,972,000 TL, 1,468 protected Pinna, 62.69 tCO₂/yr).*

---

## Scientific Parameters, Synthetic Data Transparency & Cost Assumptions

> [!NOTE]
> **Synthetic Simulation Prototype:** All spatial coordinates, station counts, habitat polygons, buoy candidates, and intervention packages are deterministically generated (`DEFAULT_SEED = 42` in `src/config.py`) within Sea of Marmara geographic bounds (`40.25°N–41.05°N`, `26.50°E–29.50°E`). The dataset contains **32 monitoring stations** across **9 Marmara regions** (`3,242` *P. nobilis* individuals, `127.17 tCO₂/yr` total blue carbon), **32 seagrass habitat polygons**, **76 mooring candidates**, and **41 intervention packages**, calibrated to published Sea of Marmara ecological benchmarks for decision-support prototyping rather than representing official field census records.

### Domain-Calibrated Ecological Parameters (`src/config.py`)

| Parameter | Value / Target | Calibration Note |
| :--- | :--- | :--- |
| Adult *Pinna nobilis* filtration rate | `6.0 L/hour` → `150 L/day` → **`54.75 m³/yr`** | Daily filtration volume scaled across 365 days (`150 × 365 / 1000`) |
| Seagrass–*Pinna* co-location share | Target **`84.4%`** (simulated: `84.39%`) | Share of *P. nobilis* individuals residing within seagrass meadows vs. bare sand |
| Erdek Bay juvenile ratio | **`57.0%`** (tagged baseline ref: `330`) | Recruitment-rich age structure benchmark in Erdek Bay |
| Seagrass bathymetric limit | **`8.5 m`** max depth | Shallow coastal light-penetration limit for Sea of Marmara meadows |
| Tuzla pocket seagrass scale | **`50–100 m²`** | Small coastal pocket meadow scale along Tuzla |
| Max anthropogenic mortality risk | **`30%`** (`0.30`) | Upper annual mortality risk cap used in risk-weighted MCLP demand |
| Blue carbon sequestration rates | `5.5` (*P. oceanica*), `4.2` (mixed), `2.8` (*C. nodosa*), `0.05` (bare sand) | Sequestration in $\text{tCO}_2/\text{ha}/\text{yr}$ by dominant habitat type |

### Unit Cost Assumptions (`UNIT_COST_ASSUMPTIONS` in `src/config.py`)

All optimization models optimize strictly in **Turkish Lira (TL)**. Approximate EUR equivalents are shown for international readability using an **approximate December 2026 reference exchange rate (`1 € ≈ 55.5 TL`)**.

| Code | Package / Unit | Cost (TL) | Approx. EUR (`1 € ≈ 55.5 TL`) | Scope & Operational Notes |
| :--- | :--- | ---: | ---: | :--- |
| `eco_mooring_unit` | Single eco-mooring buoy (baseline) | 220,000 TL | ≈ €3,964 | Helical-anchor buoy; ~195k–295k TL depending on depth and substrate |
| `eco_mooring_standard` | Eco-mooring package (standard) | 920,000 TL | ≈ €16,577 | 4 eco-mooring buoys + coastal no-anchor signage |
| `eco_mooring_expanded` | Eco-mooring package (expanded) | 1,720,000 TL | ≈ €30,991 | 8 eco-mooring buoys + acoustic/surface boundary markers |
| `monitoring` | PINA-IZ / CAYIR-IZ monitoring station | 420,000 TL | ≈ €7,568 | Scientific diving, individual tagging, and 12-month transect surveys |
| `seagrass_restoration` | Seagrass restoration package | 880,000 TL | ≈ €15,856 | Transplantation frames, sediment stabilization, and 24-month follow-up |
| `awareness` | Coastal awareness & marina outreach | 220,000 TL | ≈ €3,964 | Marina/fisher workshops, digital anchoring map, and coastal boards |

---

## Project Architecture

```text
marmara-pina-dss/
├── app.py                          # Zero-sidebar lazy-rendered Streamlit entry point (TR | EN)
├── requirements.txt                # Python dependencies (Streamlit, PuLP, Folium, Shapely, Plotly, pytest)
├── packages.txt                    # Streamlit Cloud OS dependency (coinor-cbc MILP solver)
├── LICENSE                         # MIT License (Copyright 2026 ZahidNabiCelik)
├── README.md                       # English documentation (main showcase)
├── README.tr.md                    # Turkish documentation
├── .streamlit/
│   └── config.toml                 # Marine editorial light theme & headless server config
├── data/
│   └── synthetic/
│       ├── stations.csv            # 32 monitoring stations across 9 Marmara regions
│       ├── habitats.geojson        # 32 validated GeoJSON habitat polygons
│       ├── mooring_candidates.csv  # 76 candidate eco-mooring buoy locations
│       └── interventions.csv       # 41 regional intervention & restoration packages
├── docs/
│   └── images/                     # Application screenshots for documentation
├── src/
│   ├── config.py                   # Scientific constants, blue carbon rates, TL/EUR unit costs
│   ├── data/
│   │   ├── generator.py            # Deterministic synthetic Sea of Marmara data generator
│   │   └── loader.py               # Schema-validated CSV & GeoJSON loader
│   ├── geo/
│   │   └── spatial.py              # Haversine matrices, local tangent-plane projection, Shapely buffers
│   ├── models/
│   │   ├── mcdm.py                 # Module 1: AHP (CR < 0.10), TOPSIS, 4-class mapping, sensitivity
│   │   ├── eco_mooring.py          # Module 2: PuLP/CBC MCLP + d_min spacing + filtration KPIs
│   │   └── portfolio.py            # Module 3: 0-1 Knapsack + 2-step lexicographic ε-constraint Pareto
│   └── ui/
│       ├── i18n.py                 # Full TR/EN localization dictionary & domain enum helpers
│       ├── components.py           # Editorial CSS, TL/EUR formatters, Plotly builders, methodology modal
│       ├── maps.py                 # Folium OSM / Esri Satellite maps with raised floating legends
│       ├── tab_mcdm.py             # Module 1 split-screen cockpit
│       ├── tab_mooring.py          # Module 2 split-screen cockpit
│       └── tab_portfolio.py        # Module 3 split-screen cockpit
└── tests/
    ├── test_data_generator.py      # Determinism, schema validation, ecological calibration checks
    ├── test_mcdm.py                # Spatial geometry, AHP CR validation, TOPSIS, sensitivity
    ├── test_eco_mooring.py         # MCLP optimality, budget/K_max/d_min conflict constraints
    ├── test_portfolio.py           # Knapsack constraints, prerequisite toggle, Pareto non-dominance
    └── test_ui_and_i18n.py         # TR/EN key parity, Folium/Plotly rendering, Streamlit AppTest suite
```

---

## Local Setup & Running Tests

### 1. Clone and Create a Virtual Environment

**Windows (PowerShell):**

```powershell
git clone https://github.com/ZahidNabiCelik/marmara-pina-dss.git
cd marmara-pina-dss
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**

```bash
git clone https://github.com/ZahidNabiCelik/marmara-pina-dss.git
cd marmara-pina-dss
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> [!TIP]
> `pulp` ships with bundled CBC binaries on standard desktop platforms; on Linux/Streamlit Cloud deployments, `packages.txt` installs `coinor-cbc`.

### 2. Launch the Application

```bash
streamlit run app.py
```

### 3. Run the Test Suite

```bash
pytest -v
```

All **46 tests** verify deterministic synthetic data generation and calibration, Haversine/Shapely geometry, AHP consistency ($CR < 0.10$) and TOPSIS ranking, MCLP budget/$K_{\max}$/$d_{\min}$ optimality, 0–1 Knapsack prerequisite/exclusivity constraints and exact $\varepsilon$-constraint Pareto non-dominance (including unsupported non-convex interior points), full `TR/EN` i18n key parity, Folium/Plotly rendering, and end-to-end `AppTest` cross-module state transitions.

---

## License

This project is released under the [MIT License](LICENSE) (`Copyright (c) 2026 ZahidNabiCelik`).
