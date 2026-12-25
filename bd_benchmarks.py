"""
Verified primary-source Bangladesh ground-truth benchmarks (checked 2026-12-25).

Pure-Python reference tables with zero Earth Engine dependencies, providing
official subnational and national anchors for validating satellite outputs across
agriculture (BBS/USDA), demographics (ECS/WDI), air quality (DoE), energy/climate
(BPDB/WDI), health (WHO GHO), coastal/humanitarian geography (UNHCR/OCHA FTS),
major infrastructure (CPA/BBA), and hydro-meteorology (FFWC/BMD).

Verification rule: every figure below is directly retrieved from its listed
primary official agency URL on 2026-12-25. Series unavailable or gated on primary
portals (e.g. CPA 2025/26 turnaround time, FFWC JSON API, WDI 2022-26 renewables)
are explicitly omitted or tagged as labeled historical baselines.
"""

BENCHMARKS_CHECKED_ON = "2026-12-25"

# ── 1. BBS Agriculture Wing — FY 2025-26 Final Rice & Wheat (Signed Dec 21-24, 2026) ──
# Direct ground-truth validation target for crop_detection.py (Aus/Aman/Boro rice area).
# 1 km2 = 100 ha.
BBS_FY25_26_CROPS = {
    "checked_on": BENCHMARKS_CHECKED_ON,
    "reference_period": "FY 2025-26 (Jul 2025-Jun 2026, Final)",
    "source_url": "https://bbs.gov.bd/pages/static-pages/6922e0f6933eb65569e29564",
    "rice_seasons": {
        "aus": {
            "area_ha": 945_170,
            "area_km2": 9_451.70,
            "production_mt": 2_708_191,
            "yield_mt_ha": 2.865,
            "yoy_production_pct": -3.05,
            "signed_date": "2026-06-07",
            "url": "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-bbs/2026/5/18461625-9a0e-4e8e-99f6-fb875fe21e0d.pdf",
        },
        "aman": {
            "area_ha": 5_735_186,
            "area_km2": 57_351.86,
            "production_mt": 17_358_980,
            "yield_mt_ha": 3.027,
            "yoy_production_pct": 5.11,
            "signed_date": "2026-06-30",
            "url": "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-bbs/2026/5/90dbb196-5a89-4a20-828d-8cea5ae03f9b.pdf",
        },
        "boro": {
            "area_ha": 4_839_381,
            "area_km2": 48_393.81,
            "production_mt": 21_038_729,
            "yield_mt_ha": 4.347,
            "yoy_production_pct": -1.33,
            "signed_date": "2026-12-21",
            "url": "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-bbs/2026/11/a30d5ec2-282f-4c01-a939-d34976665b16.pdf",
        },
    },
    "total_rice": {
        "area_ha": 11_519_737,
        "area_km2": 115_197.37,
        "production_mt": 41_105_900,
        "yield_mt_ha": 3.568,
        "yoy_production_pct": 1.17,
    },
    "wheat": {
        "area_ha": 277_279,
        "area_km2": 2_772.79,
        "production_mt": 1_028_781,
        "yield_mt_ha": 3.710,
        "yoy_production_pct": -1.18,
        "signed_date": "2026-12-24",
        "url": "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-bbs/2026/11/b02d9453-709b-43d0-bbe0-e7c34ec8fcb3.pdf",
    },
    "usda_fas_psd_my25_26": {
        "release_date": "2026-12-10",
        "rice_milled_mt": 37_650_000,
        "rice_area_ha": 11_750_000,
        "wheat_mt": 1_050_000,
        "wheat_area_ha": 290_000,
        "url": "https://apps.fas.usda.gov/psdonline/downloads/psd_grains_pulses_csv.zip",
    },
}

# ── 2. Bangladesh Election Commission (ECS) — Registered Voter Roll (8 Divisions) ──
# Exact 0-voter additivity across gender, 8 divisions, and 64 districts.
ECS_DIVISION_VOTERS = {
    "checked_on": BENCHMARKS_CHECKED_ON,
    "reference_period": "13th Parliamentary Election canonical roll (2026-02-12, live on ecs.gov.bd)",
    "source_url": "https://ecs.gov.bd/constituency",
    "total_voters": 127_711_899,
    "male_voters": 64_825_154,
    "female_voters": 62_885_525,
    "third_gender_voters": 1_220,
    "by_division": {
        "Dhaka": 30_491_638,
        "Chattogram": 25_660_490,
        "Rajshahi": 16_401_244,
        "Khulna": 14_322_775,
        "Rangpur": 14_184_122,
        "Mymensingh": 10_224_688,
        "Sylhet": 8_445_820,
        "Barishal": 7_981_122,
    },
}

# ── 3. Department of Environment (DoE) — Official AQI & Live CAMS Stations ────
# Direct ground-truth anchors for air_quality.py & brick_kiln.py.
DOE_AQI_BENCHMARKS = {
    "checked_on": BENCHMARKS_CHECKED_ON,
    "daily_pdf_2026_12_17": {
        "reference_date": "2026-12-17",
        "release_date": "2026-12-20",
        "url": "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-doe/2026/11/c2f25b87-652c-401b-8ebb-9d36e93d38b9.pdf",
        "stations_aqi_pm25": {
            "Dhaka": 194,
            "BSRM Chattogram": 287,
            "Rangpur": 281,
            "Gazipur": 246,
            "Gopalganj": 238,
            "Chattogram": 170,
            "Khulna": 151,
        },
    },
    "live_cams_dhaka_2026_12_25": {
        "timestamp_bst": "2026-12-25 09:05 BST",
        "url": "http://180.211.164.219:85/",
        "stations_aqi_pm25": {
            "DoE Agargaon": 373,
            "BARC Farmgate": 327,
            "BUET": 285,
            "Savar": 163,
        },
        "active_dhaka_3station_mean": 328.3,
    },
    "monthly_bulletin_2026_06": {
        "reference_period": "June 2026",
        "release_date": "2026-09-14",
        "cams_network_stations": 31,
        "dhaka_daily_mean_aqi": 118.0,
        "dhaka_daily_range_aqi": (84, 156),
        "url": "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-doe/2026/8/57e0d102-4086-4c05-a2a8-fd1126bace59.pdf",
    },
}

# ── 4. Energy, Climate, Population & Health National Ground Benchmarks ───────
NATIONAL_GEOSPATIAL_BENCHMARKS = {
    "checked_on": BENCHMARKS_CHECKED_ON,
    "population_wdi_2025": {
        "value_millions": 175.69,
        "year": 2025,
        "wdi_code": "SP.POP.TOTL",
        "wdi_lastupdated": "2026-12-16",
        "url": "https://api.worldbank.org/v2/country/BGD/indicator/SP.POP.TOTL?date=2015:2026&format=json",
    },
    "electricity_access_wdi_2024": {
        "pct_population": 99.5,
        "year": 2024,
        "wdi_code": "EG.ELC.ACCS.ZS",
        "url": "https://api.worldbank.org/v2/country/BGD/indicator/EG.ELC.ACCS.ZS?date=2010:2026&format=json",
    },
    "bpdb_generation_2026_11": {
        "reference_date": "2026-11-30",
        "release_date": "2026-12-20",
        "on_grid_installed_mw": 29_088,
        "derated_mw": 28_294,
        "captive_mw": 2_800,
        "off_grid_mw": 1_154,
        "total_installed_mw": 33_042,
        "peak_served_mw": 17_201,
        "peak_served_date": "2026-05-20",
        "url": "https://bpdb.gov.bd/pages/static-pages/6922db6e933eb65569e0a1bc",
    },
    "renewables_wdi_2021_baseline": {
        "year": 2021,
        "note": "Labeled WDI 2021 baseline; 2022-2026 unavailable (null) in WDI 2026-12-16.",
        "tfec_renewable_pct": 25.0,
        "electricity_renewable_pct": 1.51,
        "url": "https://api.worldbank.org/v2/country/BGD/indicator/EG.ELC.RNEW.ZS?date=2010:2026&format=json",
    },
    "ghg_wdi_2024": {
        "year": 2024,
        "co2_excl_lulucf_t_per_capita": 0.7155,
        "total_ghg_excl_lulucf_t_co2e_per_capita": 1.2723,
        "url": "https://api.worldbank.org/v2/country/BGD/indicator/EN.GHG.CO2.PC.CE.AR5?date=2010:2026&format=json",
    },
    "agriculture_gdp_share_wdi_2025": {
        "year": 2025,
        "pct_gdp": 11.42,
        "wdi_code": "NV.AGR.TOTL.ZS",
        "url": "https://api.worldbank.org/v2/country/BGD/indicator/NV.AGR.TOTL.ZS?date=2010:2026&format=json",
    },
    "who_gho_health": {
        "under5_mortality_per_1000_2024": 30.5,
        "under5_stunting_jme_pct_2024": 25.1,
        "under5_stunting_survey_pct_2022": 23.6,
        "maternal_mortality_per_100k_2023": 115.0,
        "life_expectancy_years_2023": 72.7,
        "oop_health_pct_che_2024": 80.49,
        "physicians_per_10k_2023": 7.22,
        "nurses_midwives_per_10k_2023": 6.64,
        "url": "https://ghoapi.azureedge.net/api/GHED_OOPSCHE_SHA2011?$filter=SpatialDim%20eq%20%27BGD%27",
    },
}

# ── 5. Coastal, Humanitarian & Major Infrastructure Spatial Anchors ──────────
INFRASTRUCTURE_AND_COASTAL_ANCHORS = {
    "checked_on": BENCHMARKS_CHECKED_ON,
    "unhcr_rohingya_2026_11_30": {
        "reference_date": "2026-11-30",
        "release_date": "2026-12-17",
        "total_individuals": 1_209_811,
        "total_households": 252_145,
        "coxs_bazar_individuals": 1_176_865,
        "coxs_bazar_households": 244_818,
        "bhasan_char_individuals": 32_946,
        "bhasan_char_households": 7_327,
        "jrp_2026_appeal_usd": 710_508_363,
        "jrp_2026_funded_usd": 540_165_995,
        "jrp_2026_coverage_pct": 76.03,
        "url": "https://data.unhcr.org/en/country/bgd",
    },
    "chittagong_port_fy25_26": {
        "reference_period": "FY 2025-26 (Signed 2026-07-13)",
        "container_teus": 3_531_118,
        "cargo_mt": 138_072_826,
        "vessels": 4_336,
        "cy2026_jan_nov_teus": 3_186_313,
        "url": "https://cpa.gov.bd/pages/static-pages/6922dc23933eb65569e0e979",
    },
    "padma_bridge_cumulative": {
        "official_ar_to_2026_06_30_crore_bdt": 3_437.54,
        "official_ar_to_2026_06_30_vehicles": 26_849_036,
        "combined_to_2026_12_23_crore_bdt": 3_865.15,
        "combined_to_2026_12_23_vehicles": 30_336_876,
        "url": "https://bba.gov.bd/pages/annual-reports",
    },
    "ffwc_dry_season_2026_12_20": {
        "issued": "2026-12-20 09:00 BST",
        "river_gauges": 17,
        "above_danger_level": 0,
        "stations_mmsl": {
            "Bahadurabad": 12.57,
            "Hardinge Bridge": 6.49,
            "Goalondo": 2.44,
            "Bhairab Bazar": 0.60,
        },
        "url": "https://api.ffwc.gov.bd/assets/uploads/fdry.pdf",
    },
    "bmd_synoptic_2026_12_25": {
        "issued_date": "2026-12-25",
        "synoptic_stations_reporting_00mm": 51,
        "min_temp_c": 10.7,
        "min_temp_station": "Tetulia",
        "max_temp_c": 29.0,
        "max_temp_station": "Ambagan",
        "nov_2026_rainfall_mm": 59,
        "nov_normal_rainfall_mm": 27,
        "url": "https://server6.bmd.gov.bd/file/2026/12/25/pdf/214365.pdf",
    },
}


def load_ecs_division_voters():
    """Return {division_name: registered_voter_count} from ECS 2026 canonical roll."""
    return {k: float(v) for k, v in ECS_DIVISION_VOTERS["by_division"].items()}


def load_bbs_fy26_rice_area_km2():
    """Return {season: harvested_area_km2} for Aus, Aman, Boro (BBS FY 2025-26 Final)."""
    return {
        season: float(rec["area_km2"])
        for season, rec in BBS_FY25_26_CROPS["rice_seasons"].items()
    }


def load_doe_aqi_stations():
    """Return {station_name: pm25_aqi} from DoE official daily AQI PDF (2026-12-17)."""
    return {
        k: float(v)
        for k, v in DOE_AQI_BENCHMARKS["daily_pdf_2026_12_17"]["stations_aqi_pm25"].items()
    }
