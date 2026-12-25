# Bangladesh Geospatial Analysis Platform

[![CI](https://github.com/deluair/bd_gis/actions/workflows/ci.yml/badge.svg)](https://github.com/deluair/bd_gis/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Satellite-based geospatial analysis of Bangladesh built on Google Earth Engine, covering water and flooding, river morphology, urbanisation, land cover, air quality, climate, agriculture, coastal change, and socio-economic proxies. Analyses run at national scope, per division, or per district, over satellite records reaching back to 1975.

The repository ships 50 flat root modules (28 Earth Engine analysis modules behind a single CLI, 3 offline raster download/compute scripts, 8 household survey/census parsers and primary-source benchmark modules, 7 core/orchestration modules, and 4 static map/report generators) plus a pure-Python `validation/` package that scores selected indicators against independent ground truth and assigns quality tiers.

## Architecture

```mermaid
flowchart LR
    GEE["Google Earth Engine Catalog (Landsat, S1/S2/S5P, MODIS, GHSL, JRC, CHIRPS, GRACE)"] --> DA["data_acquisition.py + config.py"]
    LOCAL_IN["Downloaded GeoTIFFs (local_data/)"] --> LOCAL["local_compute.py + local_landcover.py"]
    SURVEY_IN["Survey & Census Microdata (HIES, DHS, IPUMS) + Official Benchmarks"] --> SURVEY["8 Ground-Truth & Benchmark Modules (hies_*, dhs_*, ipums_*, calibrate_poverty, bd_benchmarks)"]

    DA --> MODS["28 GEE Analysis Modules"]
    MODS --> PIPE["run_pipeline.py (3-Wave Parallel CLI, 34 flags)"]
    LOCAL --> PIPE
    PIPE --> OUT["outputs/ (CSVs, HTML Maps, GeoTIFF Drive Tasks, PNGs)"]
    SURVEY --> OUT
    OUT --> VAL["validation/ (Quality Tiers A/B/C JSON Cards)"]
    OUT --> MAPS["Map & Report Scripts (generate_*.py)"]
```

## Honest scope

Not every output carries the same evidential weight, and the distinction matters more than the module count:

- **Measured.** Quantities read directly off the sensor: water extent, built-up surface area, NDVI/EVI, land surface temperature, Sentinel-5P pollutant column densities, GRACE gravity anomalies, nighttime radiance.
- **Proxy.** Composite indices with no direct satellite observable behind them: the poverty index, slum index, health risk index, energy potential, erosion susceptibility, and bare-soil salinity proxy. These are heuristically weighted combinations of measured layers useful for ranking and screening, not for reporting levels.
- **Literature-based.** Arsenic hotspots (8 zones), cyclone landfall points (8 storms), and known slum areas (12 locations) are digitised from published sources, not detected from imagery.

Only indicators listed in [validation/registry.py](validation/registry.py) have been scored against independent reference data. Everything else is uncalibrated. See [Validation](#validation).

## Setup

Requires Python 3.10 or newer and a Google Cloud project with the Earth Engine API enabled (for GEE modules).

```bash
git clone https://github.com/deluair/bd_gis.git
cd bd_gis
pip install -r requirements.txt
```

Earth Engine authentication, needed once per machine:

```bash
# 1. Register a Cloud project for Earth Engine at
#    https://code.earthengine.google.com/register
# 2. Authenticate:
earthengine authenticate
# 3. Point the pipeline at your project:
export GEE_PROJECT=your-cloud-project-id
```

`GEE_PROJECT` defaults to unset (`None`); Earth Engine uses your default configured project (`earthengine set_project`) when unset, or raises an explicit error if no project is configured.

### Environment variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `GEE_PROJECT` | unset (`None`) | Google Cloud project ID for Earth Engine billing/quota (recommended; falls back to `earthengine set_project`) |
| `BD_GIS_SCOPE` | `national` | Default geographic scope (`national`, `sylhet`, or a division name) |
| `BD_GIS_DHS_DIR` | `local_data/dhs` | Directory containing DHS Bangladesh `.zip` archives (`dhs_health.py`, `dhs_wealth.py`) |
| `BD_GIS_IPUMS_PATH` | `local_data/ipums/ipumsi_bd_comprehensive_v3.csv.gz` | Path to IPUMS International Bangladesh census `.csv.gz` (`ipums_poverty.py`, `ipums_demographics.py`) |
| `BD_GIS_THUMBNAIL_DIR` | `outputs/chapter_thumbnails` | Output directory for `generate_chapter_thumbnails.py` (also `--out-dir`) |

## Quick start

```bash
python run_pipeline.py                              # default: quick water test
python run_pipeline.py --scope sylhet --test        # fastest scope, good smoke test
python run_pipeline.py --nightlights                # a single module
python run_pipeline.py --scope sylhet --floods      # a single module, scoped
python run_pipeline.py --district Comilla --poverty # single district
python run_pipeline.py --full                       # core water pipeline
python run_pipeline.py --full-extended              # 23-task parallel pipeline
python run_pipeline.py --local                      # offline rasters, no GEE calls
```

Start with `--scope sylhet`. National-scope runs cover roughly 148,000 km2 and can take hours.

## Scope

| Scope | Coverage |
|-------|----------|
| `national` (default) | All 8 divisions (`FAO/GAUL/2015/level0`) |
| `sylhet` | Sylhet division haor wetlands, the original study area |
| `<division>` | Any single division: `barishal`, `chattogram`, `dhaka`, `khulna`, `mymensingh`, `rajshahi`, `rangpur`, `sylhet` |
| `--district <name>` | Any single district (`FAO/GAUL/2015/level2`), for example `Comilla` |

National and division scopes use fixed water thresholds because Otsu thresholding times out at large extents; `sylhet` and `--district` scopes use Otsu thresholding. `Barishal` and `Chattogram` map automatically to their FAO GAUL 2015 `ADM1_NAME` spellings (`Barisal` and `Chittagong`); `Mymensingh` logs a warning because GAUL 2015 predates its 2015 split from Dhaka.

Reference geography carried in `config.py` and domain modules: 16 rivers (4 in Sylhet scope), 19 wetlands and haors (5 in Sylhet scope), 10 urban centres, 7 economic zones, 14 coastal districts, 8 extreme flood years (1987, 1988, 1998, 2004, 2007, 2017, 2020, 2022), 12 known slum areas, 8 arsenic hotspots, and 8 cyclone landfall points.

## Analysis modules

### Water and hydrology

| Flag | Module | What it does |
|------|--------|--------------|
| `--test`, `--full` | `water_classification.py` | NDWI, MNDWI and AWEI with Otsu or fixed thresholding and majority voting |
| `--rivers` | `river_analysis.py` | Centreline extraction, channel migration, bank erosion and abandonment |
| `--floods` | `flood_analysis.py` | Monsoon and dry season extent, seasonal inundation, extreme flood years |
| `--sar` | `sar_flood.py` | Sentinel-1 SAR flood mapping, cloud-penetrating, all-weather (`-17 dB` VV) |
| `--changes` | `water_change.py` | Water occurrence, persistence, decade-wise change |
| `--haors` | `haor_analysis.py` | Haor and wetland delineation and area tracking |
| `--chars` | `char_accretion.py` | Char (river island) formation and land accretion |
| `--groundwater` | `groundwater.py` | Groundwater storage depletion from GRACE gravity data (2002–2017) |

### Land, climate and atmosphere

| Flag | Module | What it does |
|------|--------|--------------|
| `--nightlights` | `nightlights.py` | DMSP-OLS (1992–2013) and VIIRS DNB (2014+), electrification proxy |
| `--urbanization` | `urbanization.py` | GHSL built-up growth, settlement class, urban sprawl, NDBI/BUI |
| `--vegetation` | `vegetation.py` | MODIS NDVI and EVI trends, Hansen forest loss and gain |
| `--landcover` | `land_cover.py` | MODIS IGBP, Dynamic World, ESA WorldCover, Copernicus LULC |
| `--airquality` | `air_quality.py` | QA-filtered Sentinel-5P NO2, SO2, CO, aerosol index, HCHO |
| `--climate` | `climate.py` | CHIRPS rainfall, QA-masked MODIS LST, urban heat island, drought proxy |
| `--soil` | `soil_analysis.py` | OpenLandMap soil properties, erosion susceptibility, salinity proxy |

### Agriculture, coast and settlement

| Flag | Module | What it does |
|------|--------|--------------|
| `--crops` | `crop_detection.py` | Rice phenology (aman, boro, aus), crop classification, yield proxy |
| `--aquaculture` | `aquaculture.py` | Shrimp and fish pond detection, mangrove-to-pond conversion |
| `--coastal` | `coastal.py` | Shoreline change, mangrove health, low elevation coastal zone |
| `--cyclones` | `cyclone_damage.py` | Pre and post cyclone vegetation loss and flooding (30-day windows, ±5d buffer) |
| `--slums` | `slum_mapping.py` | Informal settlement proxy index and growth tracking |
| `--infrastructure` | `infrastructure.py` | Construction change, economic zones, built-up density |
| `--transport` | `transportation.py` | Connectivity gaps from nightlights and population density |
| `--kilns` | `brick_kiln.py` | Brick kiln detection via QA-masked thermal anomalies and SWIR spectral signature |

### Socio-economic proxies

| Flag | Module | What it does |
|------|--------|--------------|
| `--poverty` | `poverty.py` | Composite index: nightlight deficit, built-up deficit, population-light gap, vegetation stress |
| `--health` | `health_risk.py` | Composite index: waterlogging, heat stress, exposure, pollution, arsenic zones |
| `--energy` | `energy.py` | Solar irradiance, wind potential, biomass proxy, energy access |

### Cross-cutting and offline

| Flag | Module | What it does |
|------|--------|--------------|
| `--alerts` | `change_alerts.py` | Year-over-year anomaly flags across 5 domains (`--alerts-year` selects the year) |
| `--timelapse` | `timelapse.py` | Yearly GIF animations for urban, NDVI, water (JRC 1985–2021) and nightlights |
| `--local` | `local_compute.py`, `local_landcover.py` | Runs on locally downloaded rasters (`download_local.py`) with no Earth Engine calls |

`--full-extended` runs 23 tasks in three dependency-ordered parallel waves (Wave 1: 8 independent modules; Wave 2: 12 modules; Wave 3: `slums`, `health`, `energy`). It does **not** include `--cyclones`, `--aquaculture`, `--chars`, `--timelapse`, or `--alerts`; run those individually.

### Supporting code

| File | Role |
|------|------|
| `config.py` | Every dataset ID, boundary, GAUL alias, threshold and reference location |
| `data_acquisition.py` | Earth Engine init, sensor harmonisation, cloud masking, compositing |
| `export_utils.py` | GeoTIFF, Google Drive batch export, shapefile and CSV export |
| `visualization.py` | Interactive geemap/folium maps and 300 DPI matplotlib figures |
| `tiling.py` | Division-based tiled processing for national-scale reductions |
| `run_pipeline.py` | Main CLI orchestrator (34 flags) |
| `run_divisions.py` | Runs core extended modules once per division |
| `download_local.py` | Fetches and clips satellite products for offline computation |
| `generate_report_maps.py`, `generate_publication_maps.py` | Standalone 200 DPI static PNG map generators |
| `generate_chapter_thumbnails.py` | Standalone 1200x800 GEE chapter thumbnails (`--out-dir` or `BD_GIS_THUMBNAIL_DIR`) |
| `generate_pdf_report.py` | Standalone PDF report template (see [Known limitations](#known-limitations)) |

### Survey and ground truth

These parse household survey and census microdata and do not call Earth Engine. Raw survey files are not distributed with the repository; point `BD_GIS_DHS_DIR` and `BD_GIS_IPUMS_PATH` to local copies when running the DHS or IPUMS parsers.

| File | Source |
|------|--------|
| `bd_benchmarks.py` | Verified Dec 25, 2026 primary-source Bangladesh benchmarks (`deluair/bd-open-data@115a61c`: BBS FY25-26 crops, ECS voters, WDI/UN WPP demography & urbanization, DoE AQI, BPDB, WHO GHO, DGHS Dec 23 Dengue 8-division, UNHCR, CPA/MPA/PPA, BBA, BEPZA, DMTCL, RHD/BR, WB LPI, MoF Climate/SSN, ND-GAIN/WRI/CRI, FFWC, BMD) + `bd-gis-silicon` M5 Max receipt |
| `hies_ground_truth.py` | HIES 2022 division poverty headcount (BBS Final Report, Dec 2023; confirmed newest official HIES vintage on `2026-12-25`) |
| `hies_food_nutrition.py` | HIES 2022 food consumption, calories, expenditure |
| `dhs_health.py`, `dhs_wealth.py` | DHS child health (valid measured-z denominators), women's health, and household wealth index (`.DAT`/`.DCT`) |
| `ipums_poverty.py`, `ipums_demographics.py` | IPUMS International Bangladesh census Alkire-Foster MPI and district demographics (Horvitz-Thompson household-size correction) |
| `calibrate_poverty.py` | Affine calibration diagnostics (`pearson_r`, OLS, `r_squared`, leave-one-out CV RMSE) for satellite poverty proxy against HIES 2022 |

### Verified Ground-Truth Benchmarks (Checked 2026-12-25)

Every external national and subnational anchor in [bd_benchmarks.py](bd_benchmarks.py) was verified directly against primary official agency portals and APIs on `2026-12-25` (sealed in the 15-part Dec 25 atlas `deluair/bd-open-data@115a61c`; historical baselines are explicitly labeled and unavailable series are omitted rather than interpolated):

| Domain | Official Indicator | Verified Value | Vintage / Release | Primary Source |
|--------|--------------------|----------------|-------------------|----------------|
| Crops (`crop_detection.py`) | Total Rice (Aus + Aman + Boro, clean rice) | **41.106 MMT** across **115,197 km²** (Aus `9,452` / Aman `57,352` / Boro `48,394 km²`; `3.568 MT/ha`) | FY 2025-26 Final (`2026-12-21`) | [BBS Agriculture Wing](https://bbs.gov.bd/pages/static-pages/6922e0f6933eb65569e29564) |
| Crops (`crop_detection.py`) | Wheat Production & Harvested Area | **1.029 MMT** across **2,773 km²** (`3.710 MT/ha`, `-1.18%` YoY) | FY 2025-26 Final (`2026-12-24`) | [BBS Signed Wheat PDF](https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-bbs/2026/11/b02d9453-709b-43d0-bbe0-e7c34ec8fcb3.pdf) |
| Poverty (`hies_ground_truth.py`) | HIES Poverty Headcount (UPL / LPL) | **18.7% / 5.6%** national (`14.8%` Khulna to `26.9%` Barishal); newest official HIES vintage | 2022 Final (checked `2026-12-25`) | [BBS HIES 2022 Final PDF](https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-bbs/2024/12/22b6e770f6a84cd9a48ff636ae506818.pdf) |
| Demographics (`validation/`) | Registered Voters (8 Divisions / 64 Districts) | **127,711,899** (Dhaka `30.49M`, Chattogram `25.66M`, ... Barishal `7.98M`) | 13th Election Canonical (`2026-02-12`) | [ECS Constituency Portal](https://ecs.gov.bd/constituency) |
| Population & Urban (`poverty.py`, `urbanization.py`) | Total Population, Urban Share, Demography & Agri GDP | **175.69M** pop (`175,686,899` in `2025`; `2026` UN WPP **177.82M**); **33.24%** urban (`2025`); TFR **2.138** (`2024`); median age **26.30 yrs** & **65.83%** working-age (`2026` WPP); **11.42%** Agri GDP (`2025`) | WDI `2026-12-16` / UN WPP 2024 | [World Bank WDI API](https://api.worldbank.org/v2/country/BGD/indicator/SP.POP.TOTL?format=json&mrv=5) / [WDI Urban Share](https://api.worldbank.org/v2/country/BGD/indicator/SP.URB.TOTL.IN.ZS?format=json&mrv=5) |
| Air Quality (`air_quality.py`) | DoE Official Daily & Live CAMS PM2.5 AQI | Dhaka **194** (`2026-12-17` PDF; Gazipur `246`, Rangpur `281`); live Dhaka 3-station mean **328.3** (`2026-12-25`) | Dec 2026 (`2026-12-20` / `12-25`) | [DoE Daily AQI PDF](https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-doe/2026/11/c2f25b87-652c-401b-8ebb-9d36e93d38b9.pdf) |
| Energy & Climate (`energy.py`) | Power Capacity, Access & Carbon Intensity | **29,088 MW** on-grid (**33,042 MW** total; peak `17,201 MW`); **99.5%** access (`2024`); **0.7155** t CO2/cap (`2024`); **1.51%** renewable electricity (`2021` WDI baseline) | Nov 2026 (`2026-12-20`) / WDI `2026-12-16` | [BPDB Key Stats](https://bpdb.gov.bd/pages/static-pages/6922db6e933eb65569e0a1bc) / [WDI GHG](https://api.worldbank.org/v2/country/BGD/indicator/EN.GHG.CO2.PC.CE.AR5?date=2010:2026&format=json) |
| Health & Vector Risk (`health_risk.py`, `dhs_health.py`) | WHO GHO Core Health & DGHS 2026 Dengue (8 Divisions) | DGHS `2026-12-23`: **194,786** cases / **565** deaths (**0.2901%** CFR; Dhaka `80,438`, Chattogram `28,908`, Khulna `27,746`); WHO GHO OOP **80.49%** (`2024`), U5MR **30.5** (`2024`), IMR **24.4** (`2024`), MMR **115.11** (`2023`), WDI Life Exp **74.93 yrs** (`2024`; WHO '23 `72.7`) | `2026-12-23` / WDI `12-16` / WHO `2026` | [DGHS Dec 23 PDF](https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-dghs/2026/11/9eb1954a-90ef-4427-b7f6-f92df106df06.pdf) / [WHO GHO API](https://ghoapi.azureedge.net/api/GHED_OOPSCHE_SHA2011?$filter=SpatialDim%20eq%20%27BGD%27) |
| Coastal / Estuarine (`coastal.py`, `char_accretion.py`) | UNHCR Rohingya Camps & Bhasan Char | **1,209,811** individuals (`252,145` HH): Cox's Bazar **1,176,865** (`97.28%`), Bhasan Char **32,946** (`2.72%`); 2026 JRP **76.03%** funded (`$540.2M/$710.5M`) | `2026-11-30` (`2026-12-17`) / FTS `12-25` | [UNHCR BGD Portal](https://data.unhcr.org/en/country/bgd) / [OCHA FTS Plan 1524](https://fts.unocha.org/plans/1524/summary) |
| Infrastructure (`infrastructure.py`, `transportation.py`) | Maritime Ports (CPA, MPA, PPA) Throughput | CPA FY25-26 **3,531,118 TEUs** / **138.07M MT** (`4,336` vessels); MPA **12.25M MT** / **29,714 TEUs** (`BDT 72.57 cr` net profit); PPA **5.51M MT** (`2,962` vessels) | FY 2025-26 (`2026-07` to `12-07`) | [CPA Annual Stats](https://cpa.gov.bd/pages/static-pages/6922dc23933eb65569e0e979) / [MPA Audited PDF](https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-mpa/2026/11/a711b0eb-ab2a-464a-af9f-0469a808b4f3.pdf) |
| Economic Zones (`infrastructure.py`) | BEPZA Industrial Zones (8 EPZs + BEPZA EZ) | FY25-26 exports **$8,405.91M** (`+2.22%`, **17.51%** national share); **558,691** workers; **451** operational / **566** total units (`13.95 km²`) | FY 2025-26 (`2026-11-26`) | [BEPZA Annual Report 2025-26 PDF](https://bepza.gov.bd/public/storage/upload/annual_report/261126035421-5331Annual%20Report%202025-26.pdf) |
| Bridges, Transit & Logistics (`transportation.py`, `infrastructure.py`) | BBA Bridges/Tunnel, DMTCL Metro, RHD Roads & WB LPI | BBA 4-facility FY25-26 toll **BDT 1,809.43 cr** (**-378.63 cr** deficit); Padma cum. **3,865.15 cr** (`30.34M` veh to `12-23`); Karnaphuli Tunnel **109.86 / 10,255.28 cr** (**1.07%** recovery); MRT-6 **99.69%** / **85.11%**; RHD **22,736.58 km** (`2025`); WB LPI 2023 **2.6** (`#88/139`, Infra `2.3`) | `2023` / `2025` / FY25-26 / `2026-11-30` | [BBA AR FY25-26 PDF](https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-bba/2026/8/5a95b873-6e51-4c75-b82b-dfd0df31c350.pdf) / [WB LPI API](https://api.worldbank.org/v2/country/BGD;IND;VNM;CHN/indicator/LP.LPI.OVRL.RK?format=json&mrv=2) |
| Climate Risk & Finance (`climate.py`, `coastal.py`, `poverty.py`) | ND-GAIN, WRI, CRI, MoF Climate Budget, GCF/BCCTF & SSN | **ND-GAIN 2026**: **37.04** (`#159`; vuln `0.5435`, ready `0.2843`); **WRI 2026**: **25.70** (`#14/193`); **CRI 2027**: `#16` (`1996-2025`); FY27 Climate **BDT 51,746.16 cr** (**75.19%** adaptation); GCF BD **$488M** (`10` projects; global `$22.0B`); FY27 SSN **144,338.15 cr** (**108,958.75 cr** excl. pensions) | `2026` / FY 2026-27 (`2026-12-25` checked) | [ND-GAIN 2026 ZIP](https://gain.nd.edu/assets/647440/ndgain_countryindex_2026.zip) / [WRI 2026](https://weltrisikobericht.de/download/5125/) / [MoF Climate PDF](https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-mof/2026/5/ac6146fa-82a5-4c46-9036-52503d62b9d7.pdf) |
| Hydro-Met (`flood_analysis.py`, `climate.py`) | FFWC River Gauges & BMD Synoptic Network | FFWC `2026-12-20`: **17** dry-season gauges (**0** above danger level); BMD `2026-12-25`: **51/51** stations `00 mm` rain (min `10.7°C` Tetulia), Nov rain `59 mm` vs `27 mm` normal | `2026-12-20` / `2026-12-25` | [FFWC fdry.pdf](https://api.ffwc.gov.bd/assets/uploads/fdry.pdf) / [BMD 120h Forecast](https://server6.bmd.gov.bd/file/2026/12/25/pdf/214365.pdf) |

## Validation

`validation/` scores an indicator's per-unit output against independent reference data and writes a JSON validation card recording statistics, join coverage (`n_predicted`, `n_reference`, `n_matched`), provenance (`predicted_source`), reference citation, and caveats. `validation/calibrate.py` enforces finite-input validation (rejecting `NaN`/`Inf`) and exposes `pearson_r`, `spearman_r` (average-tie rank correlation), Fisher-z `pearson_ci_95`, `r_squared` (Nash-Sutcliffe efficiency), `mae`, `rmse`, `bias`, `categorical_stats`, and `cohens_kappa`. Pure-Python loaders in `validation/reference.py` (`hies_division_hcr`, `ecs_division_voters`, `dghs_division_dengue_cases_2026`, `load_csv_reference`) import lazily without requiring `earthengine-api`.

Quality tiers, from `validation/registry.py`:

| Tier | Continuous (Pearson r) | Categorical (overall accuracy) | Meaning |
|------|------------------------|-------------------------------|---------|
| A | r >= 0.80 | >= 0.85 | Validated against independent reference |
| B | r >= 0.50 | >= 0.70 | Calibrated, usable with stated error |
| C | below 0.50 | below 0.70 | Weak or uncalibrated |

Registered indicators:

| Indicator | Class | Reference |
|-----------|-------|-----------|
| Optical (Landsat) monsoon water extent, by division | measured | JRC Global Surface Water v1.4 Monthly History (Pekel et al. 2016) |
| Sentinel-1 SAR monsoon water extent, by division | measured | JRC Global Surface Water v1.4 Monthly History (Pekel et al. 2016) |
| Satellite poverty proxy | proxy | HIES 2022 division headcount ratio (BBS) |

The registry records a standing caveat on the optical comparison: JRC is itself Landsat-derived, so agreement there is partly circular and is not a fully independent validation. The SAR comparison is genuinely cross-sensor.

```bash
# Offline smoke test on bundled division fixture (no GEE required):
python -m validation.run gis_poverty_index \
  --predicted-csv tests/fixtures/poverty_division_pred.csv \
  --unit-col division --value-col value --period 2022

# Against live output from `python run_pipeline.py --poverty`:
python -m validation.run gis_poverty_index \
  --predicted-csv outputs/poverty/poverty_by_division.csv \
  --unit-col ADM1_NAME --value-col poverty_index_popwt --period 2020
```

A test guard (`tests/test_coverage.py`) requires every registered indicator to have an implemented reference loader.

## Data sources

| Dataset | Earth Engine ID | Period | Resolution |
|---------|-----------------|--------|------------|
| Landsat 5/7/8/9 C2 L2 | `LANDSAT/LT05,LE07,LC08,LC09/C02/T1_L2` | 1985–2025 | 30 m |
| Sentinel-1 GRD | `COPERNICUS/S1_GRD` | 2015–2024 | 10 m |
| Sentinel-2 SR | `COPERNICUS/S2_SR_HARMONIZED` | 2015–2025 | 10 m |
| Sentinel-5P (NO2, SO2, CO, aerosol, HCHO) | `COPERNICUS/S5P/OFFL/L3_*` | 2018–2025 | 1.1 km |
| JRC Global Surface Water | `JRC/GSW1_4/GlobalSurfaceWater`, `/MonthlyHistory` | 1984–2021 | 30 m |
| Dynamic World | `GOOGLE/DYNAMICWORLD/V1` | 2015–2025 | 10 m |
| ESA WorldCover | `ESA/WorldCover/v100/2020`, `v200/2021` | 2020–2021 | 10 m |
| Copernicus Global Land Cover | `COPERNICUS/Landcover/100m/Prj/Global/V3` | 2015–2019 | 100 m |
| MODIS land cover / NDVI / LST | `MODIS/061/MCD12Q1`, `MOD13A2`, `MOD11A2` | 2000–2025 | 500 m, 1 km |
| GHSL built, population, settlement | `JRC/GHSL/P2023A/GHS_BUILT_S`, `GHS_POP`, `GHS_SMOD` | 1975–2030 | 100 m, 1 km |
| WorldPop | `WorldPop/GP/100m/pop` | 2000–2020 | 100 m |
| GPW v4.11 population density | `CIESIN/GPWv411/...` | 2015 | 1 km |
| CHIRPS daily precipitation | `UCSB-CHG/CHIRPS/DAILY` | 1981–2025 | 5.5 km |
| ERA5-Land monthly | `ECMWF/ERA5_LAND/MONTHLY_AGGR` | 1950–2025 | 11 km |
| GLDAS Noah | `NASA/GLDAS/V021/NOAH/G025/T3H` | 2000–2025 | 25 km |
| GRACE mascon | `NASA/GRACE/MASS_GRIDS/MASCON_CRI` | 2002–2017 | 0.5 deg |
| SRTM / ALOS AW3D30 DEM | `USGS/SRTMGL1_003`, `JAXA/ALOS/AW3D30/V3_2` | static | 30 m |
| OpenLandMap soils (clay, sand, SOC, pH) | `OpenLandMap/SOL/...` | static | 250 m |
| Mangroves | `LANDSAT/MANGROVE_FORESTS`, `projects/global-mangrove-watch/gmw-v3` | 2000, v3 | 30 m |

## Outputs

All generated products land in `outputs/` (gitignored), organised by domain (`rivers/`, `floods/`, `sar_flood/`, `haors/`, `changes/`, `nightlights/`, `urbanization/`, `vegetation/`, `landcover/`, `airquality/`, `climate/`, `poverty/`, `infrastructure/`, `crops/`, `slums/`, `coastal/`, `cyclones/`, `soil/`, `health/`, `energy/`, `transportation/`, `aquaculture/`, `kilns/`, `groundwater/`, `chars/`, `alerts/`, `timelapse/`, `local/`, `validation/`, `report_maps/`, `publication_maps/`, `chapter_thumbnails/`).

## Key methodologies

**Water detection.** NDWI, MNDWI and AWEI combined by majority vote (2 of 3 indices agree), with Otsu auto-thresholding at `sylhet` and district scopes and fixed thresholds nationally.

**SAR flood detection.** Sentinel-1 VV backscatter below a conservative `-17 dB` threshold after 50 m circular focal-median speckle filtering; biases toward under-detection rather than false positives.

**Urban heat island.** Urban core MODIS LST minus surrounding vegetated rural ring LST, with `QC_Day` bits 0–1 quality masking applied before Kelvin-to-Celsius conversion.

**Rice phenology.** Transplanting flooding (`LSWI > 0`), peak-season greening (`NDVI > 0.4`), and post-peak harvest senescence drop (`NDVI_peak - NDVI_harvest > 0.05`, with graceful fallback when harvest scenes are cloud-masked), encoded via a 3-bit seasonal bitmask across aman (Jul–Nov), boro (Dec–May), and aus (Mar–Aug) including triple-cropped rice (`Aus+Aman+Boro`).

**Aquaculture turbidity.** Shallow turbid aquaculture ponds (ghers) are separated from clear open water and wet soil via `NDWI ∈ (0.1, 0.7)`, `MNDWI > 0.1`, visible-to-SWIR turbidity `(Green + Red) / 2 - SWIR1 > 0.05`, coastal DEM (`0–10 m`), JRC occurrence (`50–95%`), and connected-component area filtering (`0.45–450 ha`).

**Groundwater anomaly decomposition.** GRACE total water storage anomalies (`2002–2017`) are decomposed as `GWS_anom = TWS_anom - SM_anom - SW_anom`, subtracting 2004–2009 baseline means from both GLDAS soil moisture and JRC surface-water thickness, with depletion hotspots evaluated against `-0.15 cm/month` (`-1.8 cm/yr` LWE).

**Erosion susceptibility.** RUSLE-shaped normalised weighted combination of rainfall, static OpenLandMap soil erodibility, SRTM slope, and MODIS NDVI cover. Outputs a relative 0–1 index, not quantitative soil loss (`t/ha/yr`).

**Composite indices.** Poverty, slum, health risk and energy indices are normalised weighted sums of their inputs. Weights are heuristic and documented as such in source.

## Known limitations

- **Poverty composite skill:** Even after fixing percentile normalisation, the hand-weighted satellite poverty proxy shows negligible district-level correlation against IPUMS district MPI (`r = -0.038`, 95% CI `[-0.289, +0.218]`, `n = 60`; see [docs/CODEBASE_LEDGER.md](docs/CODEBASE_LEDGER.md)). Do not publish it as a poverty estimate; a supervised model trained on district ground truth is required.
- **Static PDF template:** `generate_pdf_report.py` holds static placeholder tables and narrative rather than reading live pipeline outputs from `outputs/`. Do not publish its output without rebuilding it against verified CSVs.
- **Sensor discontinuity:** DMSP-OLS digital numbers (0–63) and VIIRS radiance (`nW/cm2/sr`) are not comparable across the 2013/2014 boundary. `compute_light_change` raises `ValueError` on any cross-sensor pair.
- **Temporal coverage bounds:** GHSL epochs are 5-year (snapping is logged); WorldPop ends 2020; GRACE mascon ends 2017; JRC Monthly History ends 2021; Sentinel-5P starts mid-2018; Dynamic World starts 2015.
- **Landsat 7 SLC-off:** Post-May 2003 L7 scenes lose ~22% of pixels to scan-line striping; median compositing with L5/L8 mitigates but does not eliminate gaps.
- **Resolution and proxy ceilings:** Slum mapping at 30 m Landsat resolution is an urban-density proxy; arsenic zones are literature-based buffers; `compute_pollutant_stack` mixes incomparable units; `estimate_buildup_density` measures built-up area, not road length.
- **Administrative boundaries:** FAO GAUL 2015 level-1 boundaries carry 7 divisions (predating Mymensingh) and do not exactly match official Bangladesh boundaries.
- **Braided rivers:** The largest braided rivers (Padma, Jamuna, Meghna, Brahmaputra) can return zero erosion because their active channels exceed the analysis corridor buffer width.

## Companion native accelerator

For high-throughput local raster kernels outside Earth Engine, the companion repository [deluair/bd-gis-silicon](https://github.com/deluair/bd-gis-silicon) (`499b8aa`) provides Apple Silicon C11/NEON implementations measured at **`0.986x`** C-NEON / **`1.19x–3.97x`** C11 within the complete **`N=70`** Apple M5 Max Silicon Census ([deluair/silicon-playbook](https://github.com/deluair/silicon-playbook) `@367c9fd`: `N=66` suite median `0.999x` IQR `[0.976x, 1.026x]`, `N=70` full fleet median `0.999x` IQR `[0.979x, 1.026x]`, `579` `eor.16b -> movi.2d #0` stalls removed, `0/70` `-ffast-math`). Metadata is recorded in `bd_benchmarks.COMPANION_SILICON_RECEIPT`.

## Development & verification

```bash
pip install -r requirements-dev.txt
bash scripts/verify.sh   # ruff lint (incl. F841 + S110/S112) + syntax + 79 offline tests + privacy/link scans
```

`scripts/verify.sh` runs completely locally in under 2 seconds with zero Earth Engine credentials (automatically falling back to `uv run` if the active `pytest` lacks `numpy` or `earthengine-api`). On this public repository, `.github/workflows/ci.yml` also runs `ruff`, the offline `pytest` suite on Python 3.11 and 3.12, and a clean-environment import check across root modules.

The layout is deliberately flat: analysis modules live at the repository root and import `config as cfg`. See [CLAUDE.md](CLAUDE.md) for conventions and [docs/CODEBASE_LEDGER.md](docs/CODEBASE_LEDGER.md) for architecture truths, known quirks, and open issues.

## Citation

```bibtex
@software{hossen_bd_gis,
  author  = {Hossen, Md Deluair},
  title   = {Bangladesh Geospatial Analysis Platform},
  url     = {https://github.com/deluair/bd_gis},
  license = {MIT}
}
```

Cite the underlying datasets separately. Each carries its own attribution requirements, and the Earth Engine catalogue entry for each collection states them.

## License

MIT, see [LICENSE](LICENSE). The license covers this source code only, not the satellite datasets it reads or any survey microdata you supply.
