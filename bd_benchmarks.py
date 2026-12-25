"""
Verified primary-source Bangladesh ground-truth benchmarks (checked 2026-12-25;
sealed in the 15-part Dec 25 atlas `deluair/bd-open-data@115a61c`).

Pure-Python reference tables with zero Earth Engine dependencies, providing
official subnational and national anchors for validating satellite outputs across
agriculture (BBS/USDA), demographics (ECS/WDI/UN WPP), air quality (DoE),
energy/climate & disaster risk (BPDB/WDI/MoF/GCF/BCCT/ND-GAIN/WRI/CRI), health &
dengue surveillance (WHO GHO/DGHS HEOC), social protection (MoF SSN),
coastal/humanitarian geography (UNHCR/OCHA FTS), major infrastructure, zones &
logistics (CPA/MPA/PPA/BBA/BEPZA/DMTCL/RHD/BR/WB LPI), hydro-meteorology
(FFWC/BMD), and the verified companion Apple M5 Max native accelerator receipt
(`bd-gis-silicon`).

Verification rule: every figure below is directly retrieved from its listed
primary official agency URL on 2026-12-25. Series unavailable or gated on primary
portals (e.g. CPA 2025/26 turnaround time, FFWC JSON API, WDI 2022-26 renewables)
are explicitly omitted or tagged as labeled historical baselines.
"""

BENCHMARKS_CHECKED_ON = "2026-12-25"
ATLAS_PROVENANCE = "deluair/bd-open-data@115a61c"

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
        "value_persons": 175_686_899,
        "value_millions": 175.69,
        "year": 2025,
        "wdi_code": "SP.POP.TOTL",
        "wdi_lastupdated": "2026-12-16",
        "un_wpp_2024_mid2026_persons": 177_818_044,
        "un_wpp_2024_mid2026_millions": 177.82,
        "url": "https://api.worldbank.org/v2/country/BGD/indicator/SP.POP.TOTL?format=json&mrv=5",
        "un_wpp_url": "https://population.un.org/wpp/assets/Excel%20Files/1_Indicator%20(Standard)/CSV_FILES/WPP2024_Demographic_Indicators_Medium.csv.gz",
    },
    "demography_and_urban_wdi_unwpp": {
        "urban_population_share_pct_2025": 33.24,
        "urban_population_share_exact_pct_2025": 33.2396,
        "urban_wdi_url": "https://api.worldbank.org/v2/country/BGD/indicator/SP.URB.TOTL.IN.ZS?format=json&mrv=5",
        "tfr_births_per_woman_2024": 2.138,
        "tfr_un_wpp_2026": 2.090,
        "tfr_wdi_url": "https://api.worldbank.org/v2/country/BGD/indicator/SP.DYN.TFRT.IN?format=json&mrv=5",
        "life_expectancy_wdi_years_2024": 74.93,
        "life_expectancy_wdi_url": "https://api.worldbank.org/v2/country/BGD/indicator/SP.DYN.LE00.IN?format=json&mrv=5",
        "infant_mortality_per_1000_2024": 24.4,
        "imr_wdi_url": "https://api.worldbank.org/v2/country/BGD/indicator/SP.DYN.IMRT.IN?format=json&mrv=5",
        "adult_literacy_15plus_pct_2022_baseline": 79.0,
        "adult_literacy_wdi_url": "https://api.worldbank.org/v2/country/BGD/indicator/SE.ADT.LITR.ZS?format=json&mrv=5",
        "un_wpp_2026_median_age_years": 26.30,
        "un_wpp_2026_working_age_15_64_share_pct": 65.8321,
        "un_wpp_2026_child_dependency_pct": 41.5113,
        "un_wpp_2026_old_age_dependency_pct": 10.3903,
        "un_wpp_2026_total_dependency_pct": 51.9016,
        "un_wpp_age_url": "https://population.un.org/wpp/assets/Excel%20Files/1_Indicator%20(Standard)/CSV_FILES/WPP2024_PopulationByAge5GroupSex_Medium.csv.gz",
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
        "maternal_mortality_per_100k_2023": 115.11,
        "life_expectancy_years_2023": 72.7,
        "oop_health_pct_che_2024": 80.49,
        "physicians_per_10k_2023": 7.22,
        "nurses_midwives_per_10k_2023": 6.64,
        "url": "https://ghoapi.azureedge.net/api/GHED_OOPSCHE_SHA2011?$filter=SpatialDim%20eq%20%27BGD%27",
    },
    "dghs_dengue_2026_12_23": {
        "reference_period": "2026-01-01 to 2026-12-23 (DGHS HEOC official daily bulletin PDF)",
        "effective_date": "2026-12-23",
        "total_cases": 194_786,
        "discharged_cases": 192_713,
        "currently_admitted": 1_508,
        "total_deaths": 565,
        "cfr_pct": 0.2901,
        "cases_by_division": {
            "Dhaka": 80_438,
            "Chattogram": 28_908,
            "Khulna": 27_746,
            "Barishal": 23_891,
            "Rajshahi": 15_551,
            "Mymensingh": 9_907,
            "Rangpur": 7_082,
            "Sylhet": 1_263,
        },
        "deaths_by_division": {
            "Dhaka": 291,
            "Khulna": 89,
            "Chattogram": 59,
            "Mymensingh": 45,
            "Barishal": 36,
            "Rajshahi": 31,
            "Rangpur": 9,
            "Sylhet": 5,
        },
        "url": "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-dghs/2026/11/9eb1954a-90ef-4427-b7f6-f92df106df06.pdf",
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
    "bepza_fy25_26": {
        "reference_period": "FY 2025-26 (BEPZA Annual Report 2025-26, pub. 2026-11-26)",
        "zones_in_ar": 9,
        "operational_units": 451,
        "under_implementation_units": 115,
        "total_units": 566,
        "total_area_km2": 13.95,
        "fy26_exports_usd_millions": 8_405.91,
        "fy26_exports_yoy_pct": 2.22,
        "share_of_national_exports_pct": 17.51,
        "fy26_actual_investment_usd_millions": 286.46,
        "fy26_net_fdi_usd_millions": 283.12,
        "share_of_national_net_fdi_pct": 19.17,
        "cumulative_exports_usd_millions": 127_416.18,
        "cumulative_investment_usd_millions": 7_367.20,
        "total_employment": 558_691,
        "fy26_exports_by_zone_usd_millions": {
            "Chittagong EPZ": 2_461.51,
            "Dhaka EPZ": 1_760.55,
            "Karnaphuli EPZ": 1_230.45,
            "Adamjee EPZ": 1_179.17,
            "Cumilla EPZ": 844.54,
            "Uttara EPZ": 339.34,
            "Ishwardi EPZ": 289.33,
            "Mongla EPZ": 260.25,
            "BEPZA EZ": 40.78,
        },
        "url": "https://bepza.gov.bd/public/storage/upload/annual_report/261126035421-5331Annual%20Report%202025-26.pdf",
    },
    "bba_fy25_26_facilities": {
        "reference_period": "FY 2025-26 (BBA Annual Report FY2025-26, pub. 2026-09-30)",
        "four_facility_toll_crore_bdt": 1_809.43,
        "bba_total_income_crore_bdt": 1_888.56,
        "bba_total_expenditure_crore_bdt": 2_267.19,
        "bba_net_deficit_crore_bdt": -378.63,
        "by_facility_fy26_toll_crore_bdt": {
            "Padma Multipurpose Bridge": 907.31,
            "Jamuna Bridge": 833.71,
            "Karnaphuli Tunnel": 44.36,
            "Mukterpur Bridge": 24.05,
        },
        "karnaphuli_tunnel": {
            "length_km": 3.32,
            "construction_cost_crore_bdt": 10_255.28,
            "cumulative_toll_to_2026_06_30_crore_bdt": 109.86,
            "cumulative_vehicles_to_2026_06_30": 3_787_731,
            "fy26_vehicles": 1_430_174,
            "capital_cost_recovery_pct": 1.07,
        },
        "jamuna_bridge": {
            "length_km": 4.8,
            "construction_cost_crore_bdt": 3_745.60,
            "cumulative_toll_to_2026_06_30_crore_bdt": 10_143.00,
            "cumulative_toll_to_2026_08_crore_bdt": 10_286.77,
            "cumulative_vehicles_to_2026_06_30": 117_505_815,
        },
        "url": "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-bba/2026/8/5a95b873-6e51-4c75-b82b-dfd0df31c350.pdf",
    },
    "transport_networks_2025_2026": {
        "dmtcl_mrt_2026_11_30": {
            "mrt6_length_km": 21.26,
            "mrt6_stations": 17,
            "mrt6_uttara_motijheel_progress_pct": 99.69,
            "mrt6_motijheel_kamalapur_civil_pct": 85.11,
            "mrt6_cp07_em_ext_pct": 67.02,
            "planned_6line_network_km": 128.741,
            "planned_6line_stations": 104,
            "url": "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-dmtcl/2026/11/8701e23d-94c0-4f04-b1b2-1129c96bee1e.pdf",
        },
        "rhd_roads_2025": {
            "total_km": 22_736.58,
            "national_highway_km": 4_409.30,
            "regional_highway_km": 5_100.59,
            "zila_road_km": 13_226.69,
            "fy24_25_tolls_crore_bdt": 1_217.44,
            "url": "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-bbs/2026/7/49661c30-24aa-4c70-b22f-c5600836eacc.pdf",
        },
        "bangladesh_railway_fy23_24": {
            "total_route_km": 3_356,
            "broad_gauge_km": 1_041,
            "meter_gauge_km": 1_586,
            "dual_gauge_km": 729,
            "stations": 542,
            "fy24_25_operating_ratio_pct": 285.38,
            "url": "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-bbs/2026/7/49661c30-24aa-4c70-b22f-c5600836eacc.pdf",
        },
        "mongla_port_fy25_26": {
            "cargo_mt": 12_251_272,
            "container_teus": 29_714,
            "foreign_vessels": 815,
            "total_vessels": 987,
            "audited_revenue_crore_bdt": 407.06,
            "audited_net_profit_crore_bdt": 72.57,
            "url": "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-mpa/2026/11/a711b0eb-ab2a-464a-af9f-0469a808b4f3.pdf",
        },
        "payra_port_fy25_26": {
            "cargo_mt": 5_513_342,
            "foreign_vessels": 29,
            "domestic_vessels": 2_933,
            "total_vessels": 2_962,
            "url": "https://ppa.gov.bd/pages/static-pages/6922de60933eb65569e1a3b3",
        },
        "wb_lpi_2023_baseline": {
            "vintage": "LPI 2023 (latest 1-5 composite index; checked 2026-12-25)",
            "bangladesh_score": 2.6,
            "bangladesh_rank": 88,
            "economies_ranked": 139,
            "infrastructure_subscore": 2.3,
            "customs_subscore": 2.3,
            "timeliness_subscore": 3.0,
            "peers": {
                "China": {"score": 3.7, "rank": 19},
                "India": {"score": 3.4, "rank": 38},
                "Viet Nam": {"score": 3.3, "rank": 43},
            },
            "url": "https://api.worldbank.org/v2/country/BGD;IND;VNM;CHN/indicator/LP.LPI.OVRL.RK?format=json&mrv=2",
        },
    },
}

# ── 6. Climate Adaptation Finance & Social Safety Net Anchors (FY 2026-27) ───
CLIMATE_AND_SOCIAL_FINANCE_FY27 = {
    "checked_on": BENCHMARKS_CHECKED_ON,
    "mof_climate_budget_fy27": {
        "reference_period": "FY 2026-27 Budget (25 Ministries, MoF Finance Division)",
        "total_crore_bdt": 51_746.16,
        "yoy_vs_fy26_orig_pct": 25.57,
        "share_of_national_budget_pct": 5.52,
        "share_of_gdp_pct": 0.76,
        "operating_crore_bdt": 14_613.72,
        "development_crore_bdt": 37_132.44,
        "adaptation_total_crore_bdt": 38_905.95,
        "adaptation_share_pct": 75.19,
        "bccsap_pillars_crore_bdt": {
            "food_security_social_protection_health": 21_869.01,
            "infrastructure": 12_660.19,
            "mitigation_low_carbon": 9_924.92,
            "comprehensive_disaster_management": 4_376.75,
            "capacity_building_institutional": 1_542.22,
            "research_knowledge_management": 1_373.03,
        },
        "url": "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-mof/2026/5/ac6146fa-82a5-4c46-9036-52503d62b9d7.pdf",
    },
    "gcf_bangladesh_2026_12_25": {
        "total_projects": 10,
        "gcf_financing_usd_millions": 488.0,
        "readiness_usd_millions": 6.1,
        "single_country_projects": 7,
        "single_country_gcf_usd_millions": 418.30,
        "single_country_cofinancing_usd_millions": 169.46,
        "single_country_total_usd_millions": 587.76,
        "global_portfolio_projects": 379,
        "global_portfolio_gcf_usd_billions": 22.0,
        "global_portfolio_cofinancing_usd_billions": 63.5,
        "global_portfolio_total_usd_billions": 85.5,
        "url": "https://www.greenclimate.fund/countries/bangladesh",
        "global_dashboard_url": "https://www.greenclimate.fund/portfolio/dashboard",
    },
    "climate_vulnerability_indices_2026": {
        "nd_gain_2026_data_2024": {
            "score": 37.0372,
            "score_rounded": 37.0,
            "rank": 159,
            "vulnerability": 0.543534,
            "vulnerability_rank_most_vulnerable": 30,
            "readiness": 0.284277,
            "readiness_rank_most_ready": 156,
            "readiness_minus_vulnerability_gap": -0.259257,
            "url": "https://gain.nd.edu/assets/647440/ndgain_countryindex_2026.zip",
        },
        "worldriskindex_2026": {
            "score": 25.70,
            "rank": 14,
            "countries_ranked": 193,
            "exposure": 15.91,
            "vulnerability": 41.51,
            "storm_risk_index": 11.18,
            "storm_risk_rank": 16,
            "url": "https://weltrisikobericht.de/download/5125/",
        },
        "germanwatch_cri_2027": {
            "longterm_rank_1996_2025": 16,
            "annual_rank_2025": 34,
            "url": "https://www.germanwatch.org/sites/default/files/2026-11/CRI-2027-Full%20Report-English%20%286MB%29.pdf",
        },
    },
    "bcctf_cumulative": {
        "fy10_25_signed_crore_bdt": 4_051.72,
        "fy26_cumulative_crore_bdt": 4_151.72,
        "fy27_budget_cumulative_crore_bdt": 4_251.72,
        "completed_and_ongoing_projects": 987,
        "url": "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-bcct/2026/4/42f4fad4-3a60-4221-9e3b-e8a70468b2a7.pdf",
    },
    "mof_ssn_budget_fy27": {
        "reference_period": "FY 2026-27 Budget (90 programmes across 25 ministries)",
        "total_incl_pensions_crore_bdt": 144_338.15,
        "civil_service_pensions_crore_bdt": 35_379.40,
        "excl_pensions_crore_bdt": 108_958.75,
        "share_of_national_budget_pct": 15.39,
        "share_of_gdp_pct": 2.11,
        "excl_pensions_gdp_pct": 1.60,
        "family_card_fy27_crore_bdt": 14_500.00,
        "family_card_fy27_beneficiaries_lakh": 41.00,
        "farmer_card_fy27_crore_bdt": 1_400.00,
        "farmer_card_fy27_beneficiaries_lakh": 42.50,
        "url": "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-mof/2026/5/4d4de077-26a7-4f8f-aad1-7b3f48043897.pdf",
    },
}

# ── 7. Companion Apple M5 Max Native Accelerator Receipt ─────────────────────
# Verified against the complete N=70 Apple M5 Max Silicon Census.
COMPANION_SILICON_RECEIPT = {
    "checked_on": BENCHMARKS_CHECKED_ON,
    "companion_repo": "deluair/bd-gis-silicon",
    "companion_commit": "499b8aa",
    "companion_url": "https://github.com/deluair/bd-gis-silicon",
    "c_neon_ratio": 0.986,
    "c11_speedup_range": (1.19, 3.97),
    "census_repo": "deluair/silicon-playbook",
    "census_commit": "367c9fd",
    "census_url": "https://github.com/deluair/silicon-playbook",
    "census_suite_n": 66,
    "census_suite_median": 0.999,
    "census_suite_iqr": (0.976, 1.026),
    "census_fleet_n": 70,
    "census_fleet_median": 0.999,
    "census_fleet_iqr": (0.979, 1.026),
    "eor_movi_stalls_removed": 579,
    "ffast_math_count": 0,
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


def load_bepza_zone_exports_fy26():
    """Return {zone_name: fy25_26_exports_usd_millions} from BEPZA Annual Report 2025-26."""
    return {
        k: float(v)
        for k, v in INFRASTRUCTURE_AND_COASTAL_ANCHORS["bepza_fy25_26"][
            "fy26_exports_by_zone_usd_millions"
        ].items()
    }


def load_bba_fy26_facility_tolls():
    """Return {facility_name: fy25_26_toll_crore_bdt} from BBA Annual Report FY2025-26."""
    return {
        k: float(v)
        for k, v in INFRASTRUCTURE_AND_COASTAL_ANCHORS["bba_fy25_26_facilities"][
            "by_facility_fy26_toll_crore_bdt"
        ].items()
    }


def load_dghs_division_dengue_cases_2026():
    """Return {division_name: cumulative_cases} from DGHS HEOC Dec 23, 2026 PDF."""
    return {
        k: float(v)
        for k, v in NATIONAL_GEOSPATIAL_BENCHMARKS["dghs_dengue_2026_12_23"][
            "cases_by_division"
        ].items()
    }


def load_dghs_division_dengue_deaths_2026():
    """Return {division_name: cumulative_deaths} from DGHS HEOC Dec 23, 2026 PDF."""
    return {
        k: float(v)
        for k, v in NATIONAL_GEOSPATIAL_BENCHMARKS["dghs_dengue_2026_12_23"][
            "deaths_by_division"
        ].items()
    }
