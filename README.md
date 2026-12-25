# Bangladesh Geospatial Analysis Platform

[![CI](https://github.com/deluair/bd_gis/actions/workflows/ci.yml/badge.svg)](https://github.com/deluair/bd_gis/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Satellite-based geospatial analysis of Bangladesh built on Google Earth Engine, covering water and flooding, river morphology, urbanisation, land cover, air quality, climate, agriculture, coastal change, and socio-economic proxies. Analyses run at national scope, per division, or per district, over satellite records reaching back to 1975.

The repository ships 49 flat root modules (28 Earth Engine analysis modules behind a single CLI, 3 offline raster download/compute scripts, 7 household survey/census parsers, 7 core/orchestration modules, and 4 static map/report generators) plus a pure-Python `validation/` package that scores selected indicators against independent ground truth and assigns quality tiers.

## Architecture

```mermaid
flowchart LR
    GEE["Google Earth Engine Catalog (Landsat, S1/S2/S5P, MODIS, GHSL, JRC, CHIRPS, GRACE)"] --> DA["data_acquisition.py + config.py"]
    LOCAL_IN["Downloaded GeoTIFFs (local_data/)"] --> LOCAL["local_compute.py + local_landcover.py"]
    SURVEY_IN["Survey & Census Microdata (HIES, DHS, IPUMS)"] --> SURVEY["7 Survey Scripts (hies_*, dhs_*, ipums_*, calibrate_poverty)"]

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

`GEE_PROJECT` defaults to the original author's project, which you will not have access to, so setting it is effectively required.

### Environment variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `GEE_PROJECT` | author's GCP project | Required Google Cloud project ID for Earth Engine billing/quota |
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
| `hies_ground_truth.py` | HIES 2022 division poverty headcount (BBS Final Report, December 2023) |
| `hies_food_nutrition.py` | HIES 2022 food consumption, calories, expenditure |
| `dhs_health.py`, `dhs_wealth.py` | DHS child health, women's health, and household wealth index (`.DAT`/`.DCT`) |
| `ipums_poverty.py`, `ipums_demographics.py` | IPUMS International Bangladesh census MPI and district demographics |
| `calibrate_poverty.py` | Affine calibration diagnostics for satellite poverty proxy against HIES 2022 |

## Validation

`validation/` scores an indicator's per-unit output against independent reference data and writes a JSON validation card recording statistics, join coverage (`n_predicted`, `n_reference`, `n_matched`), provenance (`predicted_source`), reference citation, and caveats.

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
python -m validation.run gis_poverty_index \
  --predicted-csv outputs/poverty/poverty_by_division.csv \
  --unit-col division --value-col poverty_index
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

**Rice phenology.** Transplanting flooding (`LSWI > 0`) followed by peak-season greening (`NDVI > 0.4`), intersected with cropland masks, per season: aman (Jul–Nov), boro (Dec–May), aus (Mar–Aug).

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

## Development & verification

```bash
pip install -r requirements-dev.txt
bash scripts/verify.sh   # ruff lint + silent-except guard + syntax + 50 offline tests + privacy/link scans
```

`scripts/verify.sh` runs completely locally in under 2 seconds with zero Earth Engine credentials. On this public repository, `.github/workflows/ci.yml` also runs `ruff`, the offline `pytest` suite on Python 3.11 and 3.12, and a clean-environment import check across all 49 root modules.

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
