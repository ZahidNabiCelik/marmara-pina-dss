# Marmara Pina DSS

**Marmara Denizi’ndeki *Pinna nobilis* ve deniz çayırı ekosistemleri için iki dilli (`TR | EN`) mekânsal karar destek ve matematiksel optimizasyon sistemi.**

🇬🇧 For English documentation: [README.md](README.md)

[![Canlı Demo](https://img.shields.io/badge/Streamlit_Cloud-Canl%C4%B1_Demo-0D9488?style=flat-square&logo=streamlit&logoColor=white)](https://marmara-pina-dss.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.50%2B-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![PuLP CBC](https://img.shields.io/badge/Çözücü-PuLP_%2F_CBC-0F4C81?style=flat-square)](https://coin-or.github.io/pulp/)
[![Folium](https://img.shields.io/badge/CBS-Folium_%2B_Shapely-77B829?style=flat-square)](https://python-visualization.github.io/folium/)
[![Plotly](https://img.shields.io/badge/Grafikler-Plotly-3F4F75?style=flat-square&logo=plotly&logoColor=white)](https://plotly.com/python/)
[![pytest](https://img.shields.io/badge/Testler-46_başarılı-16A34A?style=flat-square&logo=pytest&logoColor=white)](tests/)
[![Lisans: MIT](https://img.shields.io/badge/Lisans-MIT-64748B?style=flat-square)](LICENSE)

**Canlı Uygulama:** [https://marmara-pina-dss.streamlit.app/](https://marmara-pina-dss.streamlit.app/)

---

## Proje Amacı ve Problem Tanımı

Marmara Denizi, kritik tehlike altındaki *Pinna nobilis* (pina) popülasyonları ile *Posidonia oceanica* ve *Cymodocea nodosa* deniz çayırı yatakları için en önemli sığınak alanlarından biridir. Kıyı ve deniz koruma planlamasında temel bir kaynak tahsisi gerilimi ortaya çıkar:

- **Ekolojik Değer:** Yüksek pina yoğunluğu, jüvenil birey katılımı (genç birey oranı), kesintisiz deniz çayırı sürekliliği ve yüksek mavi karbon tutma kapasitesi.
- **İnsan ve Demirleme Baskısı:** Kontrolsüz tekne demirlemesi deniz çayırı örtüsünü parçalamakta ve korumasız *P. nobilis* bireylerinde yıllık **%30’a kadar antropojenik ölüm riski** oluşturmaktadır.

**Marmara Pina DSS**, coğrafi bilgi sistemleri (CBS) analizini, çok kriterli karar verme (ÇKKV) yöntemlerini ve tam tamsayılı doğrusal programlamayı (MILP) yan menüsüz (*zero-sidebar*), tembel yüklemeli (*lazy-rendered*) bölünmüş ekranlı bir Streamlit kokpitinde birleştirir:

1. **Önceliklendirme:** İzleme istasyonlarını eyleme dönüştürülebilir 4 koruma sınıfına ayırır (**AHP + TOPSIS**).
2. **Yerleşim:** Helisel ankrajlı eco-mooring (mapa-şamandıra) sistemlerini salınım çatışması olmadan optimum noktalara yerleştirir (**MCLP + $d_{\min}$ Mesafe Kısıtı**).
3. **Portföy Optimizasyonu:** Bölgesel koruma ve restorasyon bütçesini baskın olmayan gerçek Pareto sınırı üzerinde tahsis eder (**Çok Amaçlı 0–1 Knapsack + 2 Aşamalı Leksikografik $\varepsilon$-Kısıt**).

Tüm mekânsal hesaplamalar, bulut ortamında ağır GDAL/pyproj bağımlılıklarına ihtiyaç duymadan **Haversine** büyük daire mesafeleri ve Marmara Denizi yerel teğet düzlem metrik projeksiyonu (`src/geo/spatial.py`) üzerinden **Shapely** ile gerçekleştirilir.

---

## 3 Modülün Teknik ve Matematiksel Özeti

### Modül 1 - Koruma Önceliği (`src/models/mcdm.py`)

32 kıyı izleme istasyonunu dört ana ölçüt ($j \in \{1,2,3,4\}$) üzerinden puanlar:

1. **Deniz Çayırı Alanı & Süreklilik** ($0.5 \cdot \text{norm}(\ln(1 + A_i)) + 0.5 \cdot C_{\text{cont},i}$, $0\text{–}100$ ölçeğinde)
2. **Jüvenil *Pinna nobilis* Oranı** (yaş yapısı / genç birey katılım göstergesi)
3. **Mavi Karbon Tutma Kapasitesi** ($\text{tCO}_2/\text{yıl}$)
4. **Demirleme & İnsan Baskısı** (kıyısal baskı indeksi, $0\text{–}100$)

#### Analitik Hiyerarşi Süreci (AHP)

Kullanıcılar dört kalibre edilmiş senaryodan (`Dengeli Koruma`, `Ekolojik Sığınak`, `Acil Tehdit`, `Mavi Karbon Odağı`) birini seçebilir veya özel normalize kaydırıcıları ayarlayabilir. İkili karşılaştırma matrisi $\mathbf{A}$ ($4 \times 4$) üzerinden temel özvektörle öncelik ağırlıkları $\mathbf{w}$ hesaplanır ve Saaty Tutarlılık Oranı ($RI_4 = 0.90$) ile denetlenir:

$$\mathbf{A}\mathbf{w} = \lambda_{\max}\mathbf{w}, \qquad CI = \frac{\lambda_{\max} - n}{n - 1}, \qquad CR = \frac{CI}{RI_n} < 0.10$$

#### TOPSIS Sıralaması ve 4 Koruma Sınıfı

Vektör normalizasyonu $r_{ij} = x_{ij} / \sqrt{\sum_k x_{kj}^2}$ ve ağırlıklandırma $v_{ij} = w_j r_{ij}$ sonrasında istasyonlar pozitif ideal ($v^+$) ve negatif ideal ($v^-$) çözümlere olan Öklid uzaklıklarına göre sıralanır:

$$C_i^* = \frac{D_i^-}{D_i^+ + D_i^-} \in [0, 1], \qquad D_i^{\pm} = \sqrt{\sum_{j=1}^{4} \left(v_{ij} - v_j^{\pm}\right)^2}$$

İçsel ekolojik değeri insan baskısından ayrıştırmak için 3 ekolojik kritere dayalı TOPSIS skoru $E_i \in [0, 1]$ ve normalize baskı skoru $P_i \in [0, 1]$ kullanılır; $e_{\text{high}} = 0.59$, $e_{\text{mid}} = 0.35$ ve uyarlanabilir baskı eşiği $p_{\text{high}} = \text{clip}\!\left(0.55 - 0.30(w_P - 0.25),\, 0.35,\, 0.75\right)$ ile 4 koruma sınıfı atanır:

| Koruma Sınıfı | Koşul | Operasyonel Anlam |
| :--- | :--- | :--- |
| **Acil Müdahale** | $E_i \ge 0.59 \;\land\; P_i \ge p_{\text{high}}$ | Yüksek ekolojik değer + yoğun demirleme tehdidi; acil mapa-şamandıra ve denetim |
| **Mutlak Koruma** | $E_i \ge 0.59 \;\land\; P_i < p_{\text{high}}$ | Yüksek ekolojik sığınak değeri; mutlak müdahalesizlik ve sıkı koruma rejimi |
| **Yüksek Koruma** | $0.35 \le E_i < 0.59$ | Orta-yüksek ekolojik değer; hedefli izleme ve mevsimsel bağlama yönetimi |
| **Restorasyon Önceliği** | $E_i < 0.35$ | Bozulmuş veya seyrek habitat; deniz çayırı transplantasyonu ve sediment iyileştirme |

Modül 1 ayrıca seçilen kriter için $w \in [0.05, 0.65]$ aralığında **Ağırlık Duyarlılık Analizi** ve **Sıra Kararlılığı** özet tablosu (`min_rank`, `max_rank`, `rank_range`, `score_std` ve sınıf değişim sayısı) sunar.

---

### Modül 2 - Mapa-Şamandıra (Eco-Mooring) Yerleşimi (`src/models/eco_mooring.py`)

İkili minimum salınım mesafesi çatışma kısıtlarını ($d_{\min}$) içeren bir **Maksimum Kapsama Yerleşim Problemi (MCLP)** modelini **PuLP / COIN-OR CBC** ile kesin optimalliğe (`gapRel = 0.0`) çözer.

- **Kümeler:** İzleme istasyonları $I$ ($|I| = 32$), aday şamandıra noktaları $J$ ($|J| = 76$), kapsama komşulukları $N_i = \{j \in J : d(i,j) \le R_{\text{kapsama}}\}$ ve Haversine mesafesiyle belirlenen çatışma çiftleri $E_{\text{conf}} = \{(j,k) \in J^2 : j < k,\; d(j,k) < d_{\min}\}$.
- **Karar Değişkenleri:** $x_j \in \{0, 1\}$ ($j$ aday noktasına şamandıra kurulması), $y_i \in \{0, 1\}$ ($i$ istasyonunun $R_{\text{kapsama}}$ yarıçapı içinde korunması).
- **Talep Ağırlık Modları ($w_i$):** Risk ağırlıklı pina ($p_i \cdot r_i$), ham pina sayısı ($p_i$) veya Modül 1 TOPSIS öncelik skoru ($C_i^*$).

$$\max_{x,y} \sum_{i \in I} w_i y_i - \varepsilon_{\text{maliyet}} \sum_{j \in J} c_j x_j$$

kısıtlar:

$$\begin{aligned}
y_i &\le \sum_{j \in N_i} x_j & \forall i &\in I & &\text{(istasyon kapsama kısıtı)} \\
\sum_{j \in J} c_j x_j &\le B & & & &\text{(kurulum bütçesi, varsayılan } 3{.}000{.}000\text{ TL)} \\
\sum_{j \in J} x_j &\le K_{\max} & & & &\text{(maksimum şamandıra sayısı, varsayılan } 15\text{)} \\
x_j + x_k &\le 1 & \forall (j,k) &\in E_{\text{conf}} & &\text{(minimum salınım mesafesi, varsayılan } d_{\min} = 80\text{ m)} \\
x_j, y_i &\in \{0, 1\} & \forall j &\in J,\; i \in I & &
\end{aligned}$$

Küçük ikincil maliyet cezası $\varepsilon_{\text{maliyet}} = (10^{-4} \min_{w_i > 0} w_i) / \sum_{j \in J} c_j$, kapsama optimalliğinden ödün vermeden eşit skorlu çözümler arasında daha düşük maliyetli yerleşimi seçer. Hesaplanan ekolojik KPI’lar: **Korunan Pina Sayısı**, **Kurtarılan Filtrasyon Kapasitesi** ($54,75\ \text{m}^3/\text{birey/yıl}$), **Önlenen Yıllık Pina Kaybı** ($\sum_{i \in I} p_i r_i y_i$) ve önlenen filtrasyon kaybı, **Korunan Deniz Çayırı Alanı** ($\text{m}^2$), **Korunan Mavi Karbon** ($\text{tCO}_2/\text{yıl}$), **Tekne Kapasitesi** ve aktif **$d_{\min}$ Çatışma Çifti** sayısıdır.

---

### Modül 3 - Koruma ve Restorasyon Portföyü (`src/models/portfolio.py`)

9 Marmara bölgesine ve 4 müdahale türüne (`eco_mooring`, `monitoring`, `seagrass_restoration`, `awareness` - `standard` ve `expanded` ölçeklerinde) yayılan 41 müdahale paketi ($P$) üzerinde **Çok Amaçlı 0–1 Knapsack** problemini çözer.

- **Karar Değişkenleri:** $z_p \in \{0, 1\}$ ($p \in P$ paketinin seçilmesi).
- **Amaç Fonksiyonları:**
  - Korunan *Pinna nobilis* bireyi: $F_1(z) = \sum_{p \in P} a_p z_p$
  - Mavi karbon tutma kapasitesi ($\text{tCO}_2/\text{yıl}$): $F_2(z) = \sum_{p \in P} b_p z_p$

$$\begin{aligned}
\sum_{p \in P} c_p z_p &\le B & & &\text{(program bütçesi, varsayılan } 8{.}000{.}000\text{ TL)} \\
\sum_{p \in P_{r,t}} z_p &\le 1 & \forall (r,t) & &\text{(bölge-tür karşılıklı dışlama, açılıp kapatılabilir)} \\
z_p &\le z_{\text{req}(p)} & \forall p : \text{req}(p) \neq \emptyset & &\text{(restorasyon }\to\text{ izleme önkoşulu, açılıp kapatılabilir)} \\
z_p &\in \{0, 1\} & \forall p \in P & &
\end{aligned}$$

1. **Normalize Ağırlıklı Toplam Modu ($\lambda_{\text{pinna}} \in [0, 1]$):** $F_1(z)$ ve $F_2(z)$ amaçlarını leksikografik çapa sınırları $[F_k^{\min}, F_k^{\max}]$ ile normalize ederek $\lambda_{\text{pinna}} \tilde{F}_1(z) + (1 - \lambda_{\text{pinna}}) \tilde{F}_2(z) - 10^{-6} (C(z) / C_{\text{all}})$ ifadesini maksimize eder.
2. **2 Aşamalı Leksikografik $\varepsilon$-Kısıt Gerçek Pareto Sınırı:** $[F_2^{\min}, F_2^{\max}]$ aralığında karbon alt sınırları ($\varepsilon$) tarar. Her alt problem önce $F_2(z) \ge \varepsilon$ kısıtı altında $F_1(z)$’yi maksimize eder (Aşama 1), ardından $F_1(z) \ge F_1^* - 10^{-6}$ değerini kilitleyerek minimum maliyet bağ-kırıcısı ile $F_2(z)$’yi iyileştirir (Aşama 2) ve baskınlık filtresi uygular. Saf ağırlıklı toplam yönteminin aksine bu yaklaşım **desteklenmeyen konveks dışı iç Pareto portföylerini** de yakalar.
3. **Bütçe–Ekolojik Etki Duyarlılık Eğrisi:** Ortak küresel referans sınırları altında artan bütçe kademelerinde bileşik ekolojik etkiyi ve milyon TL başına marjinal kazanımı hesaplar.

---

## Uygulama Ekran Görüntüleri

### Modül 1 - Koruma Önceliği (`TR` Görünümü, Dengeli AHP Senaryosu)
![Modül 1: Koruma Önceliği](docs/images/01_koruma_onceligi.png)
*32 Marmara izleme istasyonunun 4 koruma sınıfına dağılımı (`CR = 0,0225 < 0,10`), etkileşimli Folium OpenStreetMap/Esri Uydu haritası, 4-kadran ekolojik değer × baskı analizi ve ağırlık duyarlılığı.*

### Modül 2 - Mapa-Şamandıra Yerleşimi (`EN` Görünümü, Varsayılan 3.000.000 TL Bütçe)
![Modül 2: Eco-Mooring Yerleşimi](docs/images/02_eco_mooring_placement.png)
*13 şamandıranın (`K_max = 15`, %99,8 bütçe kullanımı, 28 tekne kapasitesi) 1.453 Pinna nobilis bireyini (toplamın %44,8'i) ve 79.552 m³/yıl filtrasyon kapasitesini 32 adet d_min = 80 m çatışma kısıtına uyarak koruyan optimum yerleşim çözümü.*

### Modül 3 - Restorasyon Portföyü ve Pareto Sınırı (`EN` Görünümü, 8.000.000 TL Bütçe)
![Modül 3: Restorasyon Portföyü ve Pareto Sınırı](docs/images/03_restoration_portfolio_pareto.png)
*Baskın olmayan gerçek ε-kısıt Pareto sınırı (Korunan Pina vs. Mavi Karbon tCO₂/yıl) ve λ_pinna = 0,50 ağırlığı ile seçilen aktif portföy (4 bölgede 11 paket, 7.972.000 TL, 1.468 korunan pina, 62,69 tCO₂/yıl).*

---

## Bilimsel Parametreler, Sentetik Veri Şeffaflığı ve Maliyet Varsayımları

> [!NOTE]
> **Sentetik Simülasyon Prototipi:** Tüm istasyon koordinatları, birey sayıları, habitat poligonları, aday şamandıra noktaları ve müdahale paketleri Marmara Denizi coğrafi sınırları (`40,25°K–41,05°K`, `26,50°D–29,50°D`) içinde deterministik olarak (`DEFAULT_SEED = 42`, `src/config.py`) üretilmiştir. Veri seti **9 Marmara bölgesinde 32 izleme istasyonu** (toplam `3.242` *P. nobilis* bireyi, `127,17 tCO₂/yıl` mavi karbon), **32 deniz çayırı habitat poligonu**, **76 şamandıra adayı** ve **41 müdahale paketi** içerir. Bu veriler resmî saha sayım kayıtları olmayıp Marmara Denizi ekolojik referans değerlerine kalibre edilmiş bir karar destek prototipidir.

### Alana Özgü Ekolojik Kalibrasyon Parametreleri (`src/config.py`)

| Parametre | Değer / Hedef | Kalibrasyon Açıklaması |
| :--- | :--- | :--- |
| Yetişkin *Pinna nobilis* filtrasyon hızı | `6,0 L/saat` → `150 L/gün` → **`54,75 m³/yıl`** | Günlük süzme hacminin 365 günlük yıllık karşılığı (`150 × 365 / 1000`) |
| Deniz çayırı – pina birliktelik oranı | Hedef **`%84,4`** (simülasyon: `%84,39`) | Çıplak kuma kıyasla deniz çayırı yatakları içinde yaşayan pina birey payı |
| Erdek Körfezi jüvenil oranı | **`%57,0`** (markalı referans taban: `330`) | Erdek Körfezi için genç birey katılımı / yaş yapısı kalibrasyonu |
| Deniz çayırı maksimum derinliği | **`8,5 m`** | Marmara Denizi ışık geçirgenliği kaynaklı sığ kıyı dağılım sınırı |
| Tuzla cep çayırı ölçeği | **`50–100 m²`** | Tuzla kıyı şeridindeki küçük ölçekli cep habitat alanları |
| Maksimum antropojenik ölüm riski | **`%30`** (`0,30`) | Risk ağırlıklı MCLP talebinde kullanılan yıllık üst ölüm riski sınırı |
| Mavi karbon tutma oranları | `5,5` (*P. oceanica*), `4,2` (karışık), `2,8` (*C. nodosa*), `0,05` (çıplak kum) | Baskın habitat türüne göre yıllık tutulum ($\text{tCO}_2/\text{ha}/\text{yıl}$) |

### Birim Maliyet Varsayımları (`UNIT_COST_ASSUMPTIONS` - `src/config.py`)

Tüm optimizasyon modelleri hesaplamaları doğrudan **Türk Lirası (TL)** üzerinden yürütür. Uluslararası okuyucular için gösterilen yaklaşık Euro karşılıkları **Aralık 2026 yaklaşık referans kuru (`1 € ≈ 55,5 TL`)** üzerinden hesaplanmıştır.

| Kod | Paket / Birim | Maliyet (TL) | Yaklaşık EUR (`1 € ≈ 55,5 TL`) | Kapsam ve Operasyonel Notlar |
| :--- | :--- | ---: | ---: | :--- |
| `eco_mooring_unit` | Tekil eco-mooring (mapa-şamandıra) birimi | 220.000 TL | ≈ €3.964 | Helisel ankrajlı mapa-şamandıra; derinliğe göre ~195–295 bin TL arasında değişir |
| `eco_mooring_standard` | Eco-mooring paketi (standart) | 920.000 TL | ≈ €16.577 | 4 adet eco-mooring şamandırası + kıyı demirleme yasağı tabelaları |
| `eco_mooring_expanded` | Eco-mooring paketi (genişletilmiş) | 1.720.000 TL | ≈ €30.991 | 8 adet eco-mooring şamandırası + akustik/yüzey sınır işaretleyicileri |
| `monitoring` | PINA-IZ / CAYIR-IZ izleme istasyonu | 420.000 TL | ≈ €7.568 | Bilimsel dalış, birey markalama ve 12 aylık transekt izleme çalışması |
| `seagrass_restoration` | Deniz çayırı restorasyon paketi | 880.000 TL | ≈ €15.856 | Transplantasyon çerçeveleri, sediment stabilizasyonu ve 24 aylık takip |
| `awareness` | Kıyı farkındalık ve marina eğitimi | 220.000 TL | ≈ €3.964 | Marina/balıkçı atölyeleri, dijital demirleme haritası ve bilgilendirme panoları |

---

## Proje Mimarisi

```text
marmara-pina-dss/
├── app.py                          # Yan menüsüz, tembel yüklemeli Streamlit giriş noktası (TR | EN)
├── requirements.txt                # Python bağımlılıkları (Streamlit, PuLP, Folium, Shapely, Plotly, pytest)
├── packages.txt                    # Streamlit Cloud sistem bağımlılığı (coinor-cbc MILP çözücüsü)
├── LICENSE                         # MIT Lisansı (Telif Hakkı 2026 ZahidNabiCelik)
├── README.md                       # İngilizce ana dokümantasyon
├── README.tr.md                    # Türkçe tam dokümantasyon
├── .streamlit/
│   └── config.toml                 # Denizcilik editoryal açık tema ve headless sunucu ayarları
├── data/
│   └── synthetic/
│       ├── stations.csv            # 9 Marmara bölgesinde 32 izleme istasyonu
│       ├── habitats.geojson        # 32 doğrulanmış GeoJSON habitat poligonu
│       ├── mooring_candidates.csv  # 76 aday eco-mooring şamandıra konumu
│       └── interventions.csv       # 41 bölgesel müdahale ve restorasyon paketi
├── docs/
│   └── images/                     # Dokümantasyon için uygulama ekran görüntüleri
├── src/
│   ├── config.py                   # Bilimsel sabitler, mavi karbon oranları, TL/EUR birim maliyetleri
│   ├── data/
│   │   ├── generator.py            # Deterministik sentetik Marmara Denizi veri üreteci
│   │   └── loader.py               # Şema doğrulamalı CSV ve GeoJSON yükleyici
│   ├── geo/
│   │   └── spatial.py              # Haversine matrisleri, yerel teğet düzlem projeksiyonu, Shapely tamponları
│   ├── models/
│   │   ├── mcdm.py                 # Modül 1: AHP (CR < 0,10), TOPSIS, 4 sınıf eşleme, duyarlılık
│   │   ├── eco_mooring.py          # Modül 2: PuLP/CBC MCLP + d_min mesafe kısıtı + filtrasyon KPI'ları
│   │   └── portfolio.py            # Modül 3: 0-1 Knapsack + 2 aşamalı leksikografik ε-kısıt Pareto
│   └── ui/
│       ├── i18n.py                 # Tam TR/EN yerelleştirme sözlüğü ve alan yardımcıları
│       ├── components.py           # Editoryal CSS, TL/EUR biçimlendiriciler, Plotly grafikleri, metodoloji penceresi
│       ├── maps.py                 # Yükseltilmiş yüzen lejandlı Folium OSM / Esri Uydu haritaları
│       ├── tab_mcdm.py             # Modül 1 bölünmüş ekran kokpiti
│       ├── tab_mooring.py          # Modül 2 bölünmüş ekran kokpiti
│       └── tab_portfolio.py        # Modül 3 bölünmüş ekran kokpiti
└── tests/
    ├── test_data_generator.py      # Determinizm, şema doğrulama, ekolojik kalibrasyon testleri
    ├── test_mcdm.py                # Mekânsal geometri, AHP CR doğrulama, TOPSIS, duyarlılık
    ├── test_eco_mooring.py         # MCLP optimalliği, bütçe/K_max/d_min çatışma kısıtları
    ├── test_portfolio.py           # Knapsack kısıtları, önkoşul anahtarı, Pareto baskınlık kontrolü
    └── test_ui_and_i18n.py         # TR/EN anahtar eşitliği, Folium/Plotly çizimi, Streamlit AppTest paketi
```

---

## Yerel Kurulum ve Testlerin Çalıştırılması

### 1. Depoyu Klonlayın ve Sanal Ortam Oluşturun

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
> `pulp` standart masaüstü platformlarında yerleşik CBC çözücüsü ile gelir; Linux/Streamlit Cloud dağıtımlarında ise `packages.txt` üzerinden `coinor-cbc` kurulur.

### 2. Uygulamayı Başlatın

```bash
streamlit run app.py
```

### 3. Test Paketini Çalıştırın

```bash
pytest -v
```

Toplam **46 test**; deterministik sentetik veri üretimi ve kalibrasyonunu, Haversine/Shapely geometrisini, AHP tutarlılık ($CR < 0,10$) ve TOPSIS sıralamasını, MCLP bütçe/$K_{\max}$/$d_{\min}$ optimalliğini, 0–1 Knapsack önkoşul/dışlama kısıtlarını ve gerçek $\varepsilon$-kısıt Pareto baskın olmama özelliğini (desteklenmeyen konveks dışı iç çözümler dâhil), tam `TR/EN` dil anahtarı tutarlılığını, Folium/Plotly görselleştirmelerini ve uçtan uca `AppTest` modüller arası durum geçişlerini doğrular.

---

## Lisans

Bu proje [MIT Lisansı](LICENSE) altında yayımlanmıştır (`Copyright (c) 2026 ZahidNabiCelik`).
