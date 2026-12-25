"""Quantitative invariant, statistical, benchmark, and bug-regression tests.

All tests run completely offline without Earth Engine credentials or network access.
"""
import csv
import gzip
import importlib
import math
import sys
import types
import zipfile

import numpy as np
import pytest

import bd_benchmarks
import brick_kiln
import calibrate_poverty
import change_alerts
import dhs_health
import download_local
import groundwater
import ipums_demographics
import ipums_poverty
import poverty
import river_analysis
import slum_mapping
from validation import calibrate, reference, registry


def _import_local_compute_offline(monkeypatch):
    """Import local_compute even in minimal test envs without rasterio installed."""
    if "rasterio" not in sys.modules:
        try:
            importlib.import_module("rasterio")
        except ImportError:
            rio = types.ModuleType("rasterio")
            rio_win = types.ModuleType("rasterio.windows")
            rio_win.from_bounds = lambda *a, **kw: None
            rio.windows = rio_win
            monkeypatch.setitem(sys.modules, "rasterio", rio)
            monkeypatch.setitem(sys.modules, "rasterio.windows", rio_win)
    return importlib.import_module("local_compute")


# ═══════════════════════════════════════════════════════════════════════════════
# 1. Validation & Calibration Statistical Invariants
# ═══════════════════════════════════════════════════════════════════════════════

def test_validation_rejects_nan_and_inf():
    for bad in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError, match="non-finite"):
            calibrate.pearson_r([1.0, bad, 3.0], [1.0, 2.0, 3.0])
        with pytest.raises(ValueError, match="non-finite"):
            calibrate.spearman_r([1.0, 2.0, 3.0], [1.0, bad, 3.0])
        with pytest.raises(ValueError, match="non-finite"):
            calibrate.mae([1.0, bad, 3.0], [1.0, 2.0, 3.0])
        with pytest.raises(ValueError, match="non-finite"):
            calibrate.rmse([1.0, bad, 3.0], [1.0, 2.0, 3.0])
        with pytest.raises(ValueError, match="non-finite"):
            calibrate.bias([1.0, bad, 3.0], [1.0, 2.0, 3.0])
        with pytest.raises(ValueError, match="finite"):
            registry.assign_tier("continuous", bad)


def test_spearman_r_monotonic_and_ties():
    # Strictly monotonic cubic mapping: Pearson < 1, Spearman == 1
    x = [1.0, 2.0, 3.0, 4.0, 5.0]
    y = [v ** 3 for v in x]
    assert calibrate.spearman_r(x, y) == pytest.approx(1.0)
    assert calibrate.spearman_r(x, [-v for v in y]) == pytest.approx(-1.0)
    # Tied values
    assert calibrate.spearman_r([1, 2, 2, 4], [10, 20, 20, 40]) == pytest.approx(1.0)


def test_pearson_ci_95_matches_ledger_and_bounds():
    # Ledger Open Issue 0a: n=60, r=-0.038 -> 95% CI [-0.289, +0.218]
    lo, hi = calibrate.pearson_ci_95(-0.038, 60)
    assert lo == pytest.approx(-0.289, abs=0.002)
    assert hi == pytest.approx(0.218, abs=0.002)

    # Small-sample division check (n=7): even r=0.50 spans across 0
    lo7, hi7 = calibrate.pearson_ci_95(0.50, 7)
    assert lo7 < 0.0 < hi7

    # Perfect correlation endpoint & error guards
    assert calibrate.pearson_ci_95(1.0, 10) == (1.0, 1.0)
    assert calibrate.pearson_ci_95(-1.0, 10) == (-1.0, -1.0)
    with pytest.raises(calibrate.InsufficientData):
        calibrate.pearson_ci_95(0.5, 3)
    with pytest.raises(ValueError):
        calibrate.pearson_ci_95(1.2, 10)


def test_r_squared_and_cohens_kappa():
    assert calibrate.r_squared([1, 2, 3, 4], [1, 2, 3, 4]) == pytest.approx(1.0)
    assert calibrate.r_squared([2.5, 2.5, 2.5, 2.5], [1, 2, 3, 4]) == pytest.approx(0.0)
    assert calibrate.r_squared([4, 3, 2, 1], [1, 2, 3, 4]) < 0.0
    with pytest.raises(calibrate.ZeroVariance):
        calibrate.r_squared([1, 2, 3], [5, 5, 5])

    assert calibrate.cohens_kappa(["w", "l", "w", "l"], ["w", "l", "w", "l"]) == pytest.approx(1.0)
    assert calibrate.cohens_kappa(["w", "w", "l", "l"], ["w", "l", "w", "l"]) == pytest.approx(0.0)
    assert calibrate.cohens_kappa(["w", "l", "w", "l"], ["l", "w", "l", "w"]) < 0.0


def test_calibrate_poverty_loocv_r2_and_guards():
    x = [1.0, 2.0, 3.0, 4.0, 5.0]
    y = [2.0 * v + 3.0 for v in x]
    assert calibrate_poverty.r_squared(x, y) == pytest.approx(1.0)
    assert calibrate_poverty.loocv_rmse(x, y) == pytest.approx(0.0)

    # Noisy data: R^2 == pearson_r^2 and LOOCV RMSE >= in-sample RMSE
    yn = [5.1, 6.8, 9.5, 10.6, 13.0]
    r = calibrate_poverty.pearson_r(x, yn)
    assert calibrate_poverty.r_squared(x, yn) == pytest.approx(r ** 2)
    a, b = calibrate_poverty.ols_fit(x, yn)
    in_sample_rmse = math.sqrt(sum(((a * xi + b) - yi) ** 2 for xi, yi in zip(x, yn)) / len(x))
    assert calibrate_poverty.loocv_rmse(x, yn) >= in_sample_rmse

    with pytest.raises(ValueError):
        calibrate_poverty.ols_fit([], [])
    with pytest.raises(ValueError):
        calibrate_poverty.ols_fit([1.0, float("nan")], [1.0, 2.0])
    with pytest.raises(ValueError):
        calibrate_poverty.loocv_rmse([1.0, 2.0], [1.0, 2.0])


# ═══════════════════════════════════════════════════════════════════════════════
# 2. Survey Microdata Denominator & Alkire-Foster MPI Regressions
# ═══════════════════════════════════════════════════════════════════════════════

def test_dhs_health_excludes_unmeasured_children_and_missing_v313(tmp_path):
    # Regression: prior code divided stunted/wasted/underweight by ALL KR weight,
    # diluting prevalence whenever unmeasured/deceased/flagged (9999) children existed.
    kr_zip = tmp_path / "KR_MISSING.zip"
    with zipfile.ZipFile(kr_zip, "w") as zf:
        zf.writestr(
            "TEST.DCT",
            "long v005 %8f\nbyte v024 %2f\nint hw70 %4f\nint hw71 %4f\nint hw72 %4f\n",
        )
        # Child 1: measured stunted (-250), normal whz/waz
        # Child 2: measured normal (0, 0, 0)
        # Child 3: unmeasured/flagged (9999, 9999, 9999) — MUST NOT dilute denominator
        zf.writestr(
            "TEST.DAT",
            " 1000000 3-250   0   0\n 1000000 3   0   0   0\n 1000000 3999999999999\n",
        )
    res = dhs_health.process_kids_recode("KR_MISSING.zip", "TEST_KR", dhs_dir=str(tmp_path))
    assert len(res) == 1
    assert res[0]["children"] == 3
    assert res[0]["stunted_pct"] == pytest.approx(50.0)  # 1/2 measured, NOT 33.3%

    # Women's recode: exclude missing v313 == 9 from contraception denominator
    ir_zip = tmp_path / "IR_MISSING.zip"
    with zipfile.ZipFile(ir_zip, "w") as zf:
        zf.writestr(
            "IR.DCT",
            "long v005 %8f\nbyte v024 %2f\nbyte v313 %1f\nbyte v201 %2f\n",
        )
        # Woman 1: modern method (v313=3), 2 children
        # Woman 2: missing contraception (v313=9), 4 children
        zf.writestr("IR.DAT", " 1000000 33 2\n 1000000 39 4\n")
    ir_res = dhs_health.process_women_recode("IR_MISSING.zip", "TEST_IR", dhs_dir=str(tmp_path))
    assert len(ir_res) == 1
    assert ir_res[0]["contraception_pct"] == pytest.approx(100.0)
    assert ir_res[0]["modern_method_pct"] == pytest.approx(100.0)
    assert ir_res[0]["mean_children"] == pytest.approx(3.0)


def test_ipums_mpi_childless_household_and_unknown_code_guards():
    base = {
        "YEAR": "2011", "SERIAL": "1", "GEOLEV1": "5001", "GEOLEV2": "500101",
        "URBAN": "2", "HHWT": "1",
        "WALL": "330", "ROOF": "320", "TOILET": "30", "ELECTRIC": "2", "OWNERSHIP": "2",
        "AGE": "35", "LIT": "2", "EDATTAIN": "3", "SCHOOL": "0", "EMPSTAT": "1", "LABFORCE": "2",
    }
    # Childless household (no members 6-14): MUST NOT be marked school-deprived
    res_childless = ipums_poverty.compute_household_deprivations([base])
    assert res_childless["education"] == pytest.approx(0.0)
    assert res_childless["mpi"] == pytest.approx(0.0)

    # Household with 2 school-age children where ONE is out of school: deprived in school (1/3)
    child_ok = dict(base, AGE="10", SCHOOL="2", LIT="0", EDATTAIN="1", EMPSTAT="0", LABFORCE="0")
    child_out = dict(base, AGE="8", SCHOOL="1", LIT="0", EDATTAIN="1", EMPSTAT="0", LABFORCE="0")
    res_mixed = ipums_poverty.compute_household_deprivations([base, child_ok, child_out])
    assert res_mixed["education"] == pytest.approx(1.0 / 3.0)

    # IPUMS unknown code 9 must NOT count as educated / employed / in labor force
    unknown_adult = dict(base, LIT="9", EDATTAIN="9", EMPSTAT="9", LABFORCE="9")
    res_unk = ipums_poverty.compute_household_deprivations([unknown_adult])
    assert res_unk["education"] == pytest.approx(2.0 / 3.0)  # lit_dep=1, educ_dep=1, school_dep=0
    assert res_unk["employment"] == pytest.approx(1.0)


def test_ipums_demographics_excludes_unknown_age_and_fixes_famsize_bias(tmp_path):
    gz_path = tmp_path / "demo_bias.csv.gz"
    fieldnames = [
        "YEAR", "GEOLEV1", "GEOLEV2", "PERWT", "AGE", "SEX", "LIT",
        "SCHOOL", "EMPSTAT", "DISABLED", "RELIGION", "URBAN", "MARST", "YRSCHOOL", "FAMSIZE",
    ]
    # Household A: 1 person (FAMSIZE=1)
    # Household B: 9 persons (FAMSIZE=9)
    # Plus 1 person with unknown AGE=999 and unknown LIT=9 (must not enter 65+ or literacy denom)
    rows = [
        {"YEAR": "2011", "GEOLEV1": "5001", "GEOLEV2": "500101", "PERWT": "1",
         "AGE": "30", "SEX": "1", "LIT": "2", "SCHOOL": "0", "EMPSTAT": "1",
         "DISABLED": "0", "RELIGION": "4", "URBAN": "1", "MARST": "2", "YRSCHOOL": "8", "FAMSIZE": "1"},
    ]
    for _ in range(9):
        rows.append({
            "YEAR": "2011", "GEOLEV1": "5001", "GEOLEV2": "500101", "PERWT": "1",
            "AGE": "30", "SEX": "2", "LIT": "2", "SCHOOL": "0", "EMPSTAT": "1",
            "DISABLED": "0", "RELIGION": "4", "URBAN": "1", "MARST": "2", "YRSCHOOL": "8", "FAMSIZE": "9",
        })
    # Person with unknown age 999 (FAMSIZE=0 so excluded from famsize)
    rows.append({
        "YEAR": "2011", "GEOLEV1": "5001", "GEOLEV2": "500101", "PERWT": "1",
        "AGE": "999", "SEX": "1", "LIT": "9", "SCHOOL": "9", "EMPSTAT": "9",
        "DISABLED": "0", "RELIGION": "4", "URBAN": "1", "MARST": "9", "YRSCHOOL": "99", "FAMSIZE": "0",
    })
    with gzip.open(gz_path, "wt", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    ipums_demographics.process(ipums_path=str(gz_path), output_dir=str(tmp_path))
    with open(tmp_path / "ipums_district_demographics.csv") as f:
        out = list(csv.DictReader(f))[0]

    # True mean household size of {1, 9} is 5.0 (naive per-person mean was 8.2!)
    assert float(out["mean_famsize"]) == pytest.approx(5.0)
    # AGE=999 must not inflate age_65p_pct
    assert float(out["age_65p_pct"]) == pytest.approx(0.0)
    # LIT=9 must not deflate literacy_rate
    assert float(out["literacy_rate"]) == pytest.approx(100.0)


# ═══════════════════════════════════════════════════════════════════════════════
# 3. Offline Tile Grids, Raster Math & GEE Guard Regressions
# ═══════════════════════════════════════════════════════════════════════════════

def test_download_local_tile_grids_cover_bangladesh():
    # Hansen 10x10 NW-corner tiles covering 20N-30N, 80E-100E (all of BD 20.5-26.7N, 88.0-92.7E)
    assert download_local.HANSEN_TILES == ["30N_080E", "30N_090E"]
    assert "20N_090E" not in download_local.HANSEN_TILES  # Bay of Bengal

    # JRC 10x10 NW-corner tiles
    assert download_local.JRC_TILES == ["80E_30N", "90E_30N"]

    # GHSL R2023A 4326 tiles: R7 = 20N-30N (R4 was Kazakhstan/Siberia at 50N-60N!)
    assert download_local.GHSL_TILES == ["R7_C27", "R7_C28"]


def test_local_compute_jrc_nodata_chirps_zero_and_forest_conservation(monkeypatch):
    lc = _import_local_compute_offline(monkeypatch)

    # 1. JRC occurrence 255 = nodata MUST NOT be counted as permanent water (>75)
    occ_arr = np.array([[255, 255, 90, 50], [10, 0, 80, 255]], dtype=np.uint8)
    monkeypatch.setattr(lc, "_find_files", lambda pattern, subdir=None: ["occ_tile.tif"])
    monkeypatch.setattr(lc, "_read_bd", lambda path: (occ_arr, None, 1.0))
    water = lc.compute_water_stats_local()
    assert water["permanent_km2"] == pytest.approx(2.0)  # only 90, 80 (not the three 255s!)
    assert water["seasonal_km2"] == pytest.approx(1.0)   # 50
    assert water["rare_km2"] == pytest.approx(1.0)       # 10

    # 2. CHIRPS valid 0 mm dry pixels MUST remain in mean (only -9999 nodata excluded)
    chirps_jan = np.array([[0.0, 0.0, 0.0, 40.0], [-9999.0, 0.0, 0.0, 0.0]], dtype=np.float32)

    def _fake_find(pattern, subdir=None):
        if "01" in pattern:
            return "chirps_2023_01.tif"
        raise FileNotFoundError(pattern)

    monkeypatch.setattr(lc, "_find_file", _fake_find)
    monkeypatch.setattr(lc, "_read_bd", lambda path: (chirps_jan, None, 1.0))
    rain = lc.compute_rainfall_stats_local(2023)
    # 7 valid pixels summing to 40.0 -> mean = 40/7 = 5.71 mm (prior >0 bug reported 40.0 mm!)
    assert rain["annual_mean_mm"] == pytest.approx(40.0 / 7.0, abs=0.02)

    # 3. Forest stats total loss MUST conserve identically with sum of annual loss
    tc = np.array([[50, 40, 10, 80]], dtype=np.uint8)   # 3 forest pixels (>=30), 1 non-forest (10)
    ly = np.array([[5, 0, 7, 12]], dtype=np.uint8)      # loss on px 0 (forest), px 2 (non-forest!), px 3 (forest)
    gn = np.array([[0, 1, 0, 0]], dtype=np.uint8)

    def _fake_find_files(pattern, subdir=None):
        if "treecover" in pattern:
            return ["tc.tif"]
        if "loss" in pattern:
            return ["ly.tif"]
        if "gain" in pattern:
            return ["gn.tif"]
        raise FileNotFoundError(pattern)

    def _fake_read(path):
        mapping = {"tc.tif": tc, "ly.tif": ly, "gn.tif": gn}
        return mapping[path], None, 2.0  # 2 km2 per pixel

    monkeypatch.setattr(lc, "_find_files", _fake_find_files)
    monkeypatch.setattr(lc, "_read_bd", _fake_read)
    fstats = lc.compute_forest_stats_local(tree_threshold=30)
    annual = lc.compute_forest_loss_by_year_local(tree_threshold=30)
    assert fstats["forest_2000_km2"] == pytest.approx(6.0)
    assert fstats["forest_loss_km2"] == pytest.approx(4.0)  # px 0 & px 3 only (excludes non-forest px 2)
    assert sum(r["loss_km2"] for r in annual) == pytest.approx(fstats["forest_loss_km2"])


def test_module_domain_guards_and_physical_constants():
    # Brick kiln emission input validation
    with pytest.raises(ValueError):
        brick_kiln.estimate_emissions(-1.0)
    with pytest.raises(ValueError):
        brick_kiln.estimate_emissions(float("nan"))

    # Cross-sensor guards in poverty & slum_mapping
    with pytest.raises(ValueError, match="Cross-sensor"):
        poverty.compute_poverty_change(2012, 2020, region=None)
    with pytest.raises(ValueError, match="Cross-sensor"):
        slum_mapping.compute_slum_growth(2010, 2020, region=None)

    # Zero/negative elapsed-year guard in river_analysis
    with pytest.raises(ValueError, match="positive"):
        river_analysis.compute_erosion_rate(None, None, 0)

    # Flood alert JRC coverage end-year guard (post-2021)
    post_jrc = change_alerts.detect_flood_anomaly(2023, region=None)
    assert post_jrc["triggered"] is False
    assert post_jrc["severity"] == "none"

    # Groundwater depletion threshold must be physically realistic cm/month (-0.5..-0.05)
    assert -0.5 <= groundwater.DEFAULT_DEPLETION_THRESHOLD_CM_PER_MONTH <= -0.05

    # Aquaculture reference validation rejects non-finite inputs
    import aquaculture
    with pytest.raises(ValueError, match="finite"):
        aquaculture.validate_against_reference({"Khulna": float("nan")}, {"Khulna": 100.0})

    # Local landcover WGS84 pixel area at 23.7N for 0.00025 deg (~1 arcsec) is ~0.000709 km2, not 0.0009
    lc_mod = importlib.import_module("local_landcover") if "rasterio" in sys.modules else None
    if lc_mod is not None:
        px_km2 = lc_mod._pixel_area_km2_from_res((0.00025, 0.00025))
        assert 0.00070 <= px_km2 <= 0.00072


def test_validation_reference_imports_without_earthengine(monkeypatch):
    # Regression: pure-Python validation loaders must not fail if ee is unavailable.
    monkeypatch.setitem(sys.modules, "ee", None)
    sys.modules.pop("validation.reference", None)
    ref_mod = importlib.import_module("validation.reference")
    assert len(ref_mod.load_hies_division_hcr()) == 8
    assert len(ref_mod.LOADERS["ecs_division_voters"]()) == 8


# ═══════════════════════════════════════════════════════════════════════════════
# 4. Live Dec 25, 2026 Official Ground-Truth Benchmark Conservation Tests
# ═══════════════════════════════════════════════════════════════════════════════

def test_bd_benchmarks_arithmetic_conservation_and_provenance():
    # 1. BBS FY 2025-26 Final Rice & Wheat conservation
    crops = bd_benchmarks.BBS_FY25_26_CROPS
    assert crops["checked_on"] == "2026-12-25"
    seasons = crops["rice_seasons"]
    assert sum(s["production_mt"] for s in seasons.values()) == crops["total_rice"]["production_mt"] == 41_105_900
    assert sum(s["area_ha"] for s in seasons.values()) == crops["total_rice"]["area_ha"] == 11_519_737
    for s in (*seasons.values(), crops["total_rice"], crops["wheat"]):
        assert s["area_km2"] == pytest.approx(s["area_ha"] / 100.0)
        assert s["production_mt"] / s["area_ha"] == pytest.approx(s["yield_mt_ha"], abs=0.002)

    # 2. ECS 8-division registered voters exact additivity + validation loader
    ecs = bd_benchmarks.ECS_DIVISION_VOTERS
    assert ecs["checked_on"] == "2026-12-25"
    assert len(ecs["by_division"]) == 8
    assert sum(ecs["by_division"].values()) == ecs["total_voters"] == 127_711_899
    assert ecs["male_voters"] + ecs["female_voters"] + ecs["third_gender_voters"] == ecs["total_voters"]
    assert "ecs_division_voters" in reference.LOADERS
    assert sum(reference.LOADERS["ecs_division_voters"]().values()) == pytest.approx(127_711_899.0)

    # 3. UNHCR Rohingya exact additivity + JRP coverage
    unhcr = bd_benchmarks.INFRASTRUCTURE_AND_COASTAL_ANCHORS["unhcr_rohingya_2026_11_30"]
    assert unhcr["coxs_bazar_individuals"] + unhcr["bhasan_char_individuals"] == unhcr["total_individuals"] == 1_209_811
    assert unhcr["coxs_bazar_households"] + unhcr["bhasan_char_households"] == unhcr["total_households"] == 252_145
    assert unhcr["jrp_2026_funded_usd"] / unhcr["jrp_2026_appeal_usd"] * 100 == pytest.approx(
        unhcr["jrp_2026_coverage_pct"], abs=0.01
    )

    # 4. BPDB generation capacity additivity & WDI GHG subset identity
    nat = bd_benchmarks.NATIONAL_GEOSPATIAL_BENCHMARKS
    bpdb = nat["bpdb_generation_2026_11"]
    assert bpdb["on_grid_installed_mw"] + bpdb["captive_mw"] + bpdb["off_grid_mw"] == bpdb["total_installed_mw"] == 33_042
    ghg = nat["ghg_wdi_2024"]
    assert 0 < ghg["co2_excl_lulucf_t_per_capita"] < ghg["total_ghg_excl_lulucf_t_co2e_per_capita"]

    # 5. DoE live CAMS 3-station Dhaka mean
    cams = bd_benchmarks.DOE_AQI_BENCHMARKS["live_cams_dhaka_2026_12_25"]["stations_aqi_pm25"]
    dhaka_mean = (cams["DoE Agargaon"] + cams["BARC Farmgate"] + cams["BUET"]) / 3.0
    assert dhaka_mean == pytest.approx(
        bd_benchmarks.DOE_AQI_BENCHMARKS["live_cams_dhaka_2026_12_25"]["active_dhaka_3station_mean"],
        abs=0.05,
    )


def test_local_landcover_worldpop_density_and_slum_area_wgs84(monkeypatch, tmp_path):
    """Regression: local_landcover must convert WorldPop people/pixel to people/km2
    and weight slum_proxy_km2 by WGS84 pixel area while rejecting NaN/Inf."""
    _import_local_compute_offline(monkeypatch)
    lc = importlib.import_module("local_landcover")

    # 30-arcsec pixel at 23.7N has area ~0.788 km2.
    # Pixel 0: 8,000 people -> density ~10,152/km2 (>= 10,000/km2 threshold!)
    # Pixel 1: 4,000 people -> density ~5,076/km2
    # Pixel 2: Inf (must be excluded), Pixel 3: -99999 nodata (must be excluded)
    px_area = 0.788
    arr = np.array([[8000.0, 4000.0], [float("inf"), -99999.0]], dtype=np.float32)
    fake_pop = tmp_path / "bgd_ppp_2020_1km_Aggregated.tif"
    fake_pop.write_bytes(b"")

    monkeypatch.setattr(lc, "LOCAL_DATA", str(tmp_path))
    monkeypatch.setattr(lc, "OUTPUT_DIR", str(tmp_path))
    monkeypatch.setattr(lc, "read_bd_raster", lambda path: (arr, None, None, -99999.0, None, px_area))

    stats = lc.compute_landcover_stats()
    assert stats["population_2020"] == pytest.approx(12000.0)
    assert stats["pop_density_mean"] == pytest.approx(12000.0 / (2 * px_area))

    slum = lc.compute_slum_proxy()
    assert slum["pixels_gte_10000"] == 1
    assert slum["pixels_gte_5000"] == 2
    assert isinstance(slum["slum_proxy_km2"], float)
    assert slum["slum_proxy_km2"] == pytest.approx(round(1 * px_area, 2))


def test_dhs_wealth_excludes_missing_quintile_code_9(tmp_path):
    """Regression: hv270 == 9 (missing) must not dilute quintile shares below 100%."""
    import dhs_wealth

    dct = tmp_path / "W.DCT"
    dct.write_text(
        "long hv005 %8f\nbyte hv024 %2f\nbyte hv025 %1f\nbyte hv270 %1f\nlong hv271 %7f\n"
    )
    dat = tmp_path / "W.DAT"
    # Row 1: q=1, Row 2: q=5, Row 3: q=9 (missing — must be excluded)
    dat.write_text(" 1000000 311  10000\n 1000000 315  90000\n 1000000 319      0\n")
    cols = dhs_wealth.parse_dct(str(dct))
    records = dhs_wealth.extract_wealth_from_dat(str(dat), cols)
    assert len(records) == 2
    agg = dhs_wealth.aggregate_by_division(records)
    row = agg[0]
    q_sum = sum(row[f"quintile_{q}_pct"] for q in range(1, 6))
    assert q_sum == pytest.approx(100.0)


def test_init_gee_handles_unset_project_cleanly(monkeypatch):
    """Regression: no hardcoded personal GCP project default; clear error when unset."""
    import os

    import ee

    import config as cfg
    import data_acquisition

    if not os.environ.get("GEE_PROJECT"):
        assert cfg.GEE_PROJECT is None

    monkeypatch.setattr(cfg, "GEE_PROJECT", None)

    def _fail_init(**kw):
        raise RuntimeError("no default project")

    monkeypatch.setattr(ee, "Initialize", _fail_init)
    with pytest.raises(RuntimeError, match="GEE_PROJECT is not set"):
        data_acquisition.init_gee()

    # When GEE_PROJECT is set, ee.Initialize receives project=<id>
    seen = []
    monkeypatch.setattr(cfg, "GEE_PROJECT", "example-project-123")
    monkeypatch.setattr(ee, "Initialize", lambda **kw: seen.append(kw))
    data_acquisition.init_gee()
    assert seen == [{"project": "example-project-123"}]


# ═══════════════════════════════════════════════════════════════════════════════
# 5. Wave 6B Deep Hardening, Geography, Validation & Dec 25 Infrastructure/Climate/Silicon Tests
# ═══════════════════════════════════════════════════════════════════════════════

def test_geographic_coordinates_match_verified_bangladesh_sites():
    import config as cfg
    import health_risk

    b = cfg.NATIONAL_BOUNDS
    collections = {
        "DIVISIONS": cfg.DIVISIONS,
        "NATIONAL_WETLANDS": cfg.NATIONAL_WETLANDS,
        "GROUNDWATER_HOTSPOTS": cfg.GROUNDWATER_HOTSPOTS,
        "CYCLONE_LANDFALL_POINTS": cfg.CYCLONE_LANDFALL_POINTS,
        "URBAN_CENTERS": cfg.URBAN_CENTERS,
        "ECONOMIC_ZONES": cfg.ECONOMIC_ZONES,
        "KNOWN_KILN_ZONES": cfg.KNOWN_KILN_ZONES,
        "KNOWN_SLUM_AREAS": slum_mapping.KNOWN_SLUM_AREAS,
        "ARSENIC_HOTSPOTS": health_risk.ARSENIC_HOTSPOTS,
    }
    for group, mapping in collections.items():
        for name, rec in mapping.items():
            lat = rec.get("lat", rec.get("center_lat"))
            lon = rec.get("lon", rec.get("center_lon"))
            assert b["south"] <= lat <= b["north"], f"{group}[{name}] lat {lat} out of BD bounds"
            assert b["west"] <= lon <= b["east"], f"{group}[{name}] lon {lon} out of BD bounds"

    # Regression: Uttara EPZ is in Nilphamari (Rangpur), NOT Uttara Dhaka (23.87, 90.40)
    uttara = cfg.ECONOMIC_ZONES["Uttara EPZ"]
    assert 25.7 <= uttara["lat"] <= 26.0 and 88.7 <= uttara["lon"] <= 89.0

    # Regression: Beel Dakatia is in Khulna, NOT Madaripur (23.12, 90.20)
    dakatia = cfg.NATIONAL_WETLANDS["Beel Dakatia"]
    assert 22.75 <= dakatia["lat"] <= 23.00 and 89.33 <= dakatia["lon"] <= 89.58

    # Regression: Hail Haor matches identically in SYLHET_HAORS & NATIONAL_WETLANDS
    assert cfg.SYLHET_HAORS["Hail Haor"]["lat"] == cfg.NATIONAL_WETLANDS["Hail Haor"]["lat"] == pytest.approx(24.42)
    assert cfg.SYLHET_HAORS["Hail Haor"]["lon"] == cfg.NATIONAL_WETLANDS["Hail Haor"]["lon"] == pytest.approx(91.68)


def test_urbanization_effective_epoch_span_and_modis_igbp_classes():
    import land_cover
    import urbanization

    # Regression: (2016, 2019) snaps to (2015, 2020), a 5-year GHSL delta (not 3!)
    assert urbanization._effective_epoch_span(2016, 2019) == (2015, 2020, 5)
    assert urbanization._effective_epoch_span(2016, 2017) == (2015, 2015, 0)
    with pytest.raises(ValueError, match="must differ"):
        urbanization._effective_epoch_span(2020, 2020)

    # Regression: MODIS MCD12Q1 LC_Type1 IGBP classes are strictly 1..17 (no phantom class 0)
    assert list(land_cover.MODIS_IGBP_CLASSES.keys()) == list(range(1, 18))
    assert land_cover.MODIS_IGBP_CLASSES[17] == "Water Bodies"


def test_validation_hardening_booleans_alias_collisions_and_csv_guards(tmp_path):
    from validation import run as val_run

    # Booleans are ints in Python; must be rejected as numeric scores / sample sizes
    with pytest.raises(ValueError, match="finite numeric"):
        registry.assign_tier("continuous", True)
    with pytest.raises(ValueError, match="finite"):
        calibrate.pearson_ci_95(True, 10)
    with pytest.raises(ValueError, match="integer"):
        calibrate.pearson_ci_95(0.5, True)

    # Categorical metrics reject None and NaN labels
    with pytest.raises(ValueError, match="None"):
        calibrate.categorical_stats(["a", None, "b"], ["a", "b", "b"])
    with pytest.raises(ValueError, match="non-finite"):
        calibrate.cohens_kappa([1.0, float("nan"), 2.0], [1.0, 2.0, 2.0])

    # CSV reference loader guards: missing column, duplicate unit, NaN value
    dup_csv = tmp_path / "dup.csv"
    dup_csv.write_text("division,value\nDhaka,1.0\nDhaka,2.0\n")
    with pytest.raises(ValueError, match="duplicate"):
        reference.load_csv_reference(str(dup_csv), "division", "value")

    nan_csv = tmp_path / "nan.csv"
    nan_csv.write_text("division,value\nDhaka,nan\n")
    with pytest.raises(ValueError, match="non-finite"):
        reference.load_csv_reference(str(nan_csv), "division", "value")

    with pytest.raises(KeyError, match="missing required columns"):
        reference.load_csv_reference(str(dup_csv), "division", "wrong_col")

    # Alias collision guard: supplying both GAUL "Barisal" and BBS "Barishal" must raise
    with pytest.raises(ValueError, match="duplicate predicted unit"):
        val_run.validate_indicator(
            "gis_poverty_index",
            {"Barisal": 0.4, "Barishal": 0.5, "Dhaka": 0.2, "Sylhet": 0.3},
            "2026-12-25T00:00:00Z",
            str(tmp_path),
        )


def test_domain_date_and_parameter_guards_wave6b():
    import air_quality
    import aquaculture
    import coastal

    # Pre-May-2018 end_date must raise instead of clamping start > end
    with pytest.raises(ValueError, match="2018-05-01"):
        air_quality.get_pollutant("NO2", "2017-01-01", "2017-12-31", region=None)

    # Negative iterations rejected in river centerline extraction
    with pytest.raises(ValueError, match="non-negative"):
        river_analysis.extract_centerline(None, None, iterations=-1)

    # Inverted or pre-2000 Hansen mangrove change queries rejected
    with pytest.raises(ValueError, match=">="):
        coastal.detect_mangrove_change(2020, 2010, region=None)
    with pytest.raises(ValueError, match="2000"):
        coastal.detect_mangrove_change(1995, 2020, region=None)
    with pytest.raises(ValueError, match="2000"):
        aquaculture.detect_mangrove_to_aquaculture(region=None, current_year=1998)


def test_tiling_and_ipums_non_finite_and_non_numeric_resilience():
    import tiling

    # Non-finite and non-numeric entries must not poison tile aggregations
    assert tiling.merge_area_tiles({
        "Dhaka": 12.5,
        "Sylhet": float("nan"),
        "Khulna": float("inf"),
        "BadBool": True,
        "Barisal": 7.5,
    }) == pytest.approx(20.0)

    merged_ts = tiling.merge_time_series_tiles({
        "Dhaka": [{"year": 2020, "area_km2": 10.0, "label": "wet"}],
        "Sylhet": [{"year": 2020, "area_km2": float("nan"), "label": "wet"}],
        "Khulna": [{"year": 2020, "area_km2": 5.5, "label": "wet"}],
    })
    assert merged_ts == [{"year": 2020, "area_km2": pytest.approx(15.5)}]

    # IPUMS parse_float rejects NaN/Inf by returning default
    assert ipums_poverty.parse_float("nan", 1.0) == 1.0
    assert ipums_poverty.parse_float("inf", 1.0) == 1.0
    assert ipums_demographics.parse_float("-inf", 1.0) == 1.0
    assert ipums_demographics.parse_float("2.5", 1.0) == pytest.approx(2.5)


def test_single_percentile_reducer_key_fallback_and_centerline_roi():
    import pathlib

    root = pathlib.Path(__file__).resolve().parent.parent
    for fname, key_expr, unsuffixed in (
        ("air_quality.py", "suffixed_key", "threshold.get(band)"),
        ("infrastructure.py", '"construction_density_p75"', 'threshold.get("construction_density")'),
        ("transportation.py", '"underserved_index_p60"', 'threshold.get("underserved_index")'),
    ):
        src = (root / fname).read_text(encoding="utf-8")
        assert f"threshold.contains({key_expr})" in src, f"{fname} missing single-percentile contains guard"
        assert unsuffixed in src, f"{fname} missing unsuffixed band fallback"

    river_src = (root / "river_analysis.py").read_text(encoding="utf-8")
    assert "geometry=river_roi" in river_src
    assert "geometry=water_mask.geometry()" not in river_src


def test_bd_benchmarks_infra_zones_and_transport_conservation():
    anchors = bd_benchmarks.INFRASTRUCTURE_AND_COASTAL_ANCHORS

    # 1. BEPZA FY 2025-26 exact unit additivity & zone export conservation
    bepza = anchors["bepza_fy25_26"]
    assert bepza["operational_units"] + bepza["under_implementation_units"] == bepza["total_units"] == 566
    assert bepza["total_employment"] == 558_691
    zone_exports = bd_benchmarks.load_bepza_zone_exports_fy26()
    assert len(zone_exports) == 9
    assert sum(zone_exports.values()) == pytest.approx(bepza["fy26_exports_usd_millions"], abs=0.02)

    # 2. BBA FY 2025-26 4-facility toll additivity, P&L deficit & Karnaphuli cost recovery
    bba = anchors["bba_fy25_26_facilities"]
    tolls = bd_benchmarks.load_bba_fy26_facility_tolls()
    assert len(tolls) == 4
    assert sum(tolls.values()) == pytest.approx(bba["four_facility_toll_crore_bdt"], abs=1e-6)
    assert (bba["bba_total_income_crore_bdt"] - bba["bba_total_expenditure_crore_bdt"]) == pytest.approx(
        bba["bba_net_deficit_crore_bdt"], abs=1e-6
    )
    kt = bba["karnaphuli_tunnel"]
    assert kt["cumulative_toll_to_2026_06_30_crore_bdt"] / kt["construction_cost_crore_bdt"] * 100 == pytest.approx(
        kt["capital_cost_recovery_pct"], abs=0.01
    )

    # 3. RHD, Bangladesh Railway, Payra Port & DMTCL MRT-6 network conservation
    net = anchors["transport_networks_2025_2026"]
    rhd = net["rhd_roads_2025"]
    assert (rhd["national_highway_km"] + rhd["regional_highway_km"] + rhd["zila_road_km"]) == pytest.approx(
        rhd["total_km"], abs=1e-6
    )
    br = net["bangladesh_railway_fy23_24"]
    assert br["broad_gauge_km"] + br["meter_gauge_km"] + br["dual_gauge_km"] == br["total_route_km"] == 3_356
    ppa = net["payra_port_fy25_26"]
    assert ppa["foreign_vessels"] + ppa["domestic_vessels"] == ppa["total_vessels"] == 2_962
    assert net["dmtcl_mrt_2026_11_30"]["mrt6_uttara_motijheel_progress_pct"] == pytest.approx(99.69)
    assert net["dmtcl_mrt_2026_11_30"]["mrt6_motijheel_kamalapur_civil_pct"] == pytest.approx(85.11)


def test_bd_benchmarks_climate_ssn_fy27_and_silicon_census_receipt():
    fin = bd_benchmarks.CLIMATE_AND_SOCIAL_FINANCE_FY27
    assert fin["checked_on"] == "2026-12-25"

    # 1. MoF Climate Budget FY 2026-27 split & adaptation pillars
    clim = fin["mof_climate_budget_fy27"]
    assert (clim["operating_crore_bdt"] + clim["development_crore_bdt"]) == pytest.approx(
        clim["total_crore_bdt"], abs=1e-6
    )
    pillars = clim["bccsap_pillars_crore_bdt"]
    assert sum(pillars.values()) == pytest.approx(clim["total_crore_bdt"], abs=0.05)
    adapt = (
        pillars["food_security_social_protection_health"]
        + pillars["infrastructure"]
        + pillars["comprehensive_disaster_management"]
    )
    assert adapt == pytest.approx(clim["adaptation_total_crore_bdt"], abs=1e-6)
    assert adapt / clim["total_crore_bdt"] * 100 == pytest.approx(clim["adaptation_share_pct"], abs=0.01)

    # 2. GCF & BCCTF conservation
    gcf = fin["gcf_bangladesh_2026_12_25"]
    assert (gcf["single_country_gcf_usd_millions"] + gcf["single_country_cofinancing_usd_millions"]) == pytest.approx(
        gcf["single_country_total_usd_millions"], abs=1e-6
    )
    bcctf = fin["bcctf_cumulative"]
    assert bcctf["fy10_25_signed_crore_bdt"] + 100.0 == pytest.approx(bcctf["fy26_cumulative_crore_bdt"])
    assert bcctf["fy26_cumulative_crore_bdt"] + 100.0 == pytest.approx(bcctf["fy27_budget_cumulative_crore_bdt"])

    # 3. MoF SSN FY 2026-27 pension decomposition & Family Card flagship
    ssn = fin["mof_ssn_budget_fy27"]
    assert (ssn["civil_service_pensions_crore_bdt"] + ssn["excl_pensions_crore_bdt"]) == pytest.approx(
        ssn["total_incl_pensions_crore_bdt"], abs=1e-6
    )
    assert ssn["family_card_fy27_crore_bdt"] == pytest.approx(14_500.0)
    assert ssn["family_card_fy27_beneficiaries_lakh"] == pytest.approx(41.0)

    # 4. Companion Apple M5 Max Silicon Census receipt
    sil = bd_benchmarks.COMPANION_SILICON_RECEIPT
    assert sil["companion_repo"] == "deluair/bd-gis-silicon"
    assert sil["companion_commit"] == "499b8aa"
    assert sil["c_neon_ratio"] == pytest.approx(0.986)
    assert sil["c11_speedup_range"] == (1.19, 3.97)
    assert sil["census_suite_n"] == 66
    assert sil["census_fleet_n"] == 70
    assert sil["census_fleet_median"] == pytest.approx(0.999)
    assert sil["eor_movi_stalls_removed"] == 579
    assert sil["ffast_math_count"] == 0


# ═══════════════════════════════════════════════════════════════════════════════
# 6. Wave 20A Hardening (Landsat Windows, DCT/Zip-Slip, Hansen Pairing, Part 15)
# ═══════════════════════════════════════════════════════════════════════════════

def test_landsat_collection_sensor_date_window_guards(monkeypatch):
    import data_acquisition

    # Inverted or equal date ranges must fail fast
    with pytest.raises(ValueError, match="must precede"):
        data_acquisition.get_landsat_collection("2021-10-01", "2021-09-30", region="R")
    with pytest.raises(ValueError, match="must precede"):
        data_acquisition.get_landsat_collection("2021-07-01", "2021-07-01", region="R")

    class _FakeCol:
        def __init__(self, calls):
            self.calls = list(calls)

        def merge(self, other):
            return _FakeCol(self.calls + other.calls)

    recorded = []

    def _fake_get(sensor_key, s_start, s_end, region):
        assert s_start < s_end, f"{sensor_key} got inverted window {s_start}..{s_end}"
        recorded.append((sensor_key, s_start, s_end))
        return _FakeCol([(sensor_key, s_start, s_end)])

    monkeypatch.setattr(data_acquisition, "_get_landsat_collection", _fake_get)

    # 2013 dry season (predates L8 2013-04-01 launch): L8 MUST be excluded
    recorded.clear()
    data_acquisition.get_landsat_collection("2012-12-01", "2013-02-28", region="R")
    sensors_2013_dry = [s for s, _, _ in recorded]
    assert "L5" in sensors_2013_dry and "L7" in sensors_2013_dry
    assert "L8" not in sensors_2013_dry

    # 2021 monsoon (predates L9 2021-10-01 launch): L9 MUST be excluded
    recorded.clear()
    data_acquisition.get_landsat_collection("2021-07-01", "2021-09-30", region="R")
    sensors_2021_monsoon = [s for s, _, _ in recorded]
    assert "L8" in sensors_2021_monsoon
    assert "L9" not in sensors_2021_monsoon


def test_dhs_decimal_dct_widths_and_zip_slip_guards(tmp_path):
    import dhs_wealth

    # Regression: %8.2f must parse as width 8 (not 82!), preserving later offsets
    dct = tmp_path / "decimal.DCT"
    dct.write_text(
        "float v005 %8.2f\nbyte v024 %2f\nfloat hw70 %-6.1f\n"
    )
    cols_h = dhs_health.parse_dct(str(dct))
    cols_w = dhs_wealth.parse_dct(str(dct))
    for cols in (cols_h, cols_w):
        assert cols["v005"]["start"] == 0 and cols["v005"]["width"] == 8
        assert cols["v024"]["start"] == 8 and cols["v024"]["width"] == 2
        assert cols["hw70"]["start"] == 10 and cols["hw70"]["width"] == 6

    # Zip-slip traversal archives must be rejected across DHS & GHSL extractors
    evil_zip = tmp_path / "evil.zip"
    with zipfile.ZipFile(evil_zip, "w") as zf:
        zf.writestr("../../escape.tif", "malicious")

    with pytest.raises(ValueError, match="Unsafe zip member"):
        dhs_health.extract_from_zip("evil.zip", dhs_dir=str(tmp_path))
    with pytest.raises(ValueError, match="Unsafe zip member"):
        dhs_wealth.process_survey("evil.zip", "EVIL", dhs_dir=str(tmp_path))
    with pytest.raises(ValueError, match="Unsafe zip member"):
        download_local.unzip_ghsl(evil_zip)


def test_local_compute_hansen_loss_dedup_and_tile_pairing(monkeypatch):
    lc = _import_local_compute_offline(monkeypatch)

    # Deduplication when both *_loss_* and *_lossyear_* match "*loss*"
    mixed = [
        "Hansen_GFC-2023-v1.11_loss_30N_080E_bd.tif",
        "Hansen_GFC-2023-v1.11_loss_30N_090E_bd.tif",
        "Hansen_GFC-2023-v1.11_lossyear_30N_080E_bd.tif",
        "Hansen_GFC-2023-v1.11_lossyear_30N_090E_bd.tif",
    ]
    selected = lc._select_hansen_loss_paths(mixed)
    assert len(selected) == 2
    assert all("lossyear" in p for p in selected)

    # Tile-ID pairing matches regardless of list order and catches missing tiles
    tc = [
        "Hansen_GFC-2023-v1.11_treecover2000_30N_080E_bd.tif",
        "Hansen_GFC-2023-v1.11_treecover2000_30N_090E_bd.tif",
    ]
    ly_rev = [
        "Hansen_GFC-2023-v1.11_lossyear_30N_090E_bd.tif",
        "Hansen_GFC-2023-v1.11_lossyear_30N_080E_bd.tif",
    ]
    paired = lc._pair_hansen_tiles(tc, ly_rev)
    assert paired == [(tc[0], ly_rev[1]), (tc[1], ly_rev[0])]

    with pytest.raises(ValueError, match="Missing matching Hansen tile"):
        lc._pair_hansen_tiles(tc, [ly_rev[0]])


def test_climate_nightlights_and_boolean_calibration_guards():
    import climate
    import nightlights

    for bad_month in (0, 13, -1, True):
        with pytest.raises(ValueError, match="month"):
            climate.get_chirps_monthly(2023, bad_month, region=None)

    with pytest.raises(ValueError, match="buffer_urban"):
        climate.compute_uhi_effect(2023, "Dhaka", buffer_urban=0, buffer_rural=25000)
    with pytest.raises(ValueError, match="buffer_rural"):
        climate.compute_uhi_effect(2023, "Dhaka", buffer_urban=5000, buffer_rural=6000)
    with pytest.raises(ValueError, match="ref_start"):
        climate.compute_drought_severity(2023, region=None, ref_start=2020, ref_end=2010)

    with pytest.raises(ValueError, match="step"):
        nightlights.compute_light_time_series(2014, 2020, region=None, step=0)
    with pytest.raises(ValueError, match="start_year"):
        nightlights.compute_light_time_series(2022, 2018, region=None, step=1)

    # Boolean values must not silently coerce to 0.0/1.0 in calibration or validation
    with pytest.raises(ValueError, match="boolean"):
        calibrate.pearson_r([True, False, True], [1.0, 2.0, 3.0])
    with pytest.raises(ValueError, match="finite numeric"):
        calibrate_poverty.pearson_r([True, False, True], [1.0, 2.0, 3.0])
    with pytest.raises(ValueError, match="finite numeric"):
        calibrate_poverty.ols_fit([1.0, True, 3.0], [1.0, 2.0, 3.0])


def test_bd_benchmarks_part15_dengue_demography_climate_risk_and_lpi():
    assert bd_benchmarks.ATLAS_PROVENANCE == "deluair/bd-open-data@115a61c"
    nat = bd_benchmarks.NATIONAL_GEOSPATIAL_BENCHMARKS

    # 1. DGHS Dec 23, 2026 Dengue 8-division exact additivity + validation loader
    dengue = nat["dghs_dengue_2026_12_23"]
    assert len(dengue["cases_by_division"]) == 8
    assert sum(dengue["cases_by_division"].values()) == dengue["total_cases"] == 194_786
    assert sum(dengue["deaths_by_division"].values()) == dengue["total_deaths"] == 565
    assert (
        dengue["discharged_cases"] + dengue["currently_admitted"] + dengue["total_deaths"]
        == dengue["total_cases"]
    )
    assert dengue["total_deaths"] / dengue["total_cases"] * 100 == pytest.approx(
        dengue["cfr_pct"], abs=0.0005
    )
    assert "dghs_division_dengue_cases_2026" in reference.LOADERS
    assert sum(reference.LOADERS["dghs_division_dengue_cases_2026"]().values()) == pytest.approx(194_786.0)
    assert sum(bd_benchmarks.load_dghs_division_dengue_deaths_2026().values()) == pytest.approx(565.0)

    # 2. Demography & Urbanization WDI 2025 + UN WPP 2024 (2026) exact dependency identity
    pop = nat["population_wdi_2025"]
    assert pop["value_persons"] == 175_686_899
    assert pop["un_wpp_2024_mid2026_persons"] == 177_818_044
    demo = nat["demography_and_urban_wdi_unwpp"]
    assert demo["urban_population_share_pct_2025"] == pytest.approx(33.24)
    assert (
        demo["un_wpp_2026_child_dependency_pct"] + demo["un_wpp_2026_old_age_dependency_pct"]
        == pytest.approx(demo["un_wpp_2026_total_dependency_pct"], abs=1e-4)
    )
    wa = demo["un_wpp_2026_working_age_15_64_share_pct"]
    assert (100.0 - wa) / wa * 100.0 == pytest.approx(
        demo["un_wpp_2026_total_dependency_pct"], abs=1e-3
    )

    # 3. Climate Risk (ND-GAIN 2026, WorldRiskIndex 2026, CRI 2027) & GCF global portfolio
    fin = bd_benchmarks.CLIMATE_AND_SOCIAL_FINANCE_FY27
    gcf = fin["gcf_bangladesh_2026_12_25"]
    assert (
        gcf["global_portfolio_gcf_usd_billions"] + gcf["global_portfolio_cofinancing_usd_billions"]
        == pytest.approx(gcf["global_portfolio_total_usd_billions"], abs=1e-6)
    )
    cr = fin["climate_vulnerability_indices_2026"]
    ndg = cr["nd_gain_2026_data_2024"]
    assert (ndg["readiness"] - ndg["vulnerability"]) == pytest.approx(
        ndg["readiness_minus_vulnerability_gap"], abs=1e-6
    )
    assert (ndg["readiness"] - ndg["vulnerability"] + 1.0) * 50.0 == pytest.approx(
        ndg["score"], abs=1e-3
    )
    wri = cr["worldriskindex_2026"]
    assert math.sqrt(wri["exposure"] * wri["vulnerability"]) == pytest.approx(wri["score"], abs=0.01)
    assert wri["rank"] == 14 and wri["countries_ranked"] == 193

    # 4. World Bank LPI 2023 logistics baseline
    lpi = bd_benchmarks.INFRASTRUCTURE_AND_COASTAL_ANCHORS["transport_networks_2025_2026"][
        "wb_lpi_2023_baseline"
    ]
    assert lpi["bangladesh_score"] == pytest.approx(2.6)
    assert lpi["bangladesh_rank"] == 88 and lpi["economies_ranked"] == 139
