"""Offline unit tests for config, pure helpers, and module bug regressions.

All tests run without Google Earth Engine credentials or network access.
"""
import datetime
import importlib
import sys
import types

import pytest

import aquaculture
import brick_kiln
import change_alerts
import config as cfg
import cyclone_damage
import data_acquisition
import haor_analysis
import nightlights
import urbanization
import water_change


@pytest.fixture(autouse=True)
def _restore_scope():
    original_scope = cfg.SCOPE
    yield
    cfg.set_scope(original_scope)


def test_set_scope_national_sylhet_division_and_district():
    cfg.set_scope("national")
    assert cfg.DEFAULT_THRESHOLD_METHOD == "fixed"
    assert cfg.MAX_PIXELS == 1e12
    assert cfg.DISTRICTS is None
    assert len(cfg.RIVERS) == 16
    assert len(cfg.HAORS) == 19
    assert cfg.scope_label() == "Bangladesh"

    cfg.set_scope("sylhet")
    assert cfg.DEFAULT_THRESHOLD_METHOD == "otsu"
    assert cfg.MAX_PIXELS == 1e10
    assert cfg.DISTRICTS == cfg.SYLHET_DISTRICTS
    assert len(cfg.RIVERS) == 4
    assert len(cfg.HAORS) == 5
    assert cfg.scope_label() == "Sylhet Haor Wetlands"

    cfg.set_scope("barishal")
    assert cfg.DEFAULT_THRESHOLD_METHOD == "fixed"
    assert cfg.scope_label() == "Barishal Division, Bangladesh"

    cfg.set_scope("district:Comilla")
    assert cfg.DEFAULT_THRESHOLD_METHOD == "otsu"
    assert cfg.MAX_PIXELS == 1e9
    assert cfg.scope_label() == "Comilla District, Bangladesh"


def test_resolve_gaul_division_name_handles_bbs_aliases(capsys):
    assert data_acquisition.resolve_gaul_division_name("barishal") == "Barisal"
    assert data_acquisition.resolve_gaul_division_name("Barishal") == "Barisal"
    assert data_acquisition.resolve_gaul_division_name("chattogram") == "Chittagong"
    assert data_acquisition.resolve_gaul_division_name("dhaka") == "Dhaka"
    assert data_acquisition.resolve_gaul_division_name("mymensingh") == "Mymensingh"
    assert "predate Mymensingh" in capsys.readouterr().out


def test_get_seasonal_dates():
    assert data_acquisition.get_seasonal_dates(2020, "dry") == ("2019-12-01", "2020-02-28")
    assert data_acquisition.get_seasonal_dates(2020, "monsoon") == ("2020-07-01", "2020-09-30")
    with pytest.raises(ValueError):
        data_acquisition.get_seasonal_dates(2020, "winter")


def test_nightlights_sensor_helpers_and_cross_sensor_guard():
    assert nightlights._sensor_for_year(2013) == "DMSP-OLS"
    assert nightlights._sensor_for_year(2014) == "VIIRS-DNB"
    assert nightlights._lit_threshold_for_year(2013) == nightlights.DMSP_LIT_THRESHOLD
    assert nightlights._lit_threshold_for_year(2014) == nightlights.VIIRS_LIT_THRESHOLD
    assert nightlights._sensor_scale_range(2013) == (0, 63)
    assert nightlights._sensor_scale_range(2014) == (0, 200)

    # Both forward and reverse cross-sensor comparisons must raise ValueError.
    with pytest.raises(ValueError, match="Cross-sensor"):
        nightlights.compute_light_change(2012, 2015, region=None)
    with pytest.raises(ValueError, match="Cross-sensor"):
        nightlights.compute_light_change(2020, 2010, region=None)


def test_urbanization_epoch_snap_and_same_year_guard():
    assert urbanization._snap_to_epoch(2017) == 2015
    assert urbanization._snap_to_epoch(2018) == 2020
    assert urbanization._snap_to_epoch(2020) == 2020
    with pytest.raises(ValueError, match="must differ"):
        urbanization.compute_urbanization_rate(2020, 2020, region=None)


def test_water_change_decade_ranges():
    ranges = water_change.get_decade_ranges()
    assert ranges == [
        (1985, 1994, "1985-1994"),
        (1995, 2004, "1995-2004"),
        (2005, 2014, "2005-2014"),
        (2015, 2025, "2015-2025"),
    ]


def test_cyclone_pre_post_windows_do_not_overlap_landfall():
    # Regression test: prior offsets (-33/-3 and +5/+35) overlapped across landfall by 22 days.
    for name, info in cfg.CYCLONE_LANDFALL_POINTS.items():
        landfall = datetime.date.fromisoformat(info["date"])
        pre_start_s, pre_end_s = cyclone_damage._date_range(info["date"], -20)
        post_start_s, post_end_s = cyclone_damage._date_range(info["date"], 20)

        pre_start = datetime.date.fromisoformat(pre_start_s)
        pre_end = datetime.date.fromisoformat(pre_end_s)
        post_start = datetime.date.fromisoformat(post_start_s)
        post_end = datetime.date.fromisoformat(post_end_s)

        assert (pre_end - pre_start).days == 30, f"{name} pre window != 30 days"
        assert (post_end - post_start).days == 30, f"{name} post window != 30 days"
        assert (landfall - pre_end).days == 5, f"{name} pre window must end 5d before landfall"
        assert (post_start - landfall).days == 5, f"{name} post window must start 5d after landfall"
        assert pre_end < landfall < post_start


def test_brick_kiln_estimate_emissions_numeric():
    res = brick_kiln.estimate_emissions(4.0)
    assert res["estimated_kiln_count"] == pytest.approx(100.0)
    assert res["co2_tonnes_per_year"] == pytest.approx(460000.0)
    assert res["pm25_tonnes_per_year"] == pytest.approx(150.0)


def test_aquaculture_validate_against_reference_and_config_link():
    assert aquaculture.AQUACULTURE_ZONES is cfg.AQUACULTURE_ZONES

    perfect = aquaculture.validate_against_reference(
        {"Khulna": 100.0, "Satkhira": 200.0, "Bagerhat": 150.0},
        {"Khulna": 100.0, "Satkhira": 200.0, "Bagerhat": 150.0},
    )
    assert perfect["n"] == 3
    assert perfect["r_squared"] == pytest.approx(1.0)
    assert perfect["rmse"] == pytest.approx(0.0)
    assert perfect["mean_absolute_error"] == pytest.approx(0.0)

    empty = aquaculture.validate_against_reference({"A": 1.0}, {"B": 2.0})
    assert empty["n"] == 0
    assert empty["r_squared"] is None

    const_ref = aquaculture.validate_against_reference({"A": 1.0, "B": 2.0}, {"A": 5.0, "B": 5.0})
    assert const_ref["r_squared"] is None


def test_change_alerts_year_guards_without_gee():
    forest_early = change_alerts.detect_forest_loss_alerts(2000, region=None)
    assert forest_early["triggered"] is False
    assert forest_early["severity"] == "none"

    forest_late = change_alerts.detect_forest_loss_alerts(2025, region=None)
    assert forest_late["triggered"] is False

    construction_early = change_alerts.detect_construction_surge(2015, region=None)
    assert construction_early["triggered"] is False
    assert construction_early["severity"] == "none"

    aq_early = change_alerts.detect_air_quality_spike(2018, region=None)
    assert aq_early["triggered"] is False
    assert aq_early["severity"] == "none"


def test_haor_avg_seasonal_cycle_handles_floats_and_none(monkeypatch):
    def fake_cycle(haor_name, year):
        return [
            {"month": 1, "area_km2": 10.0 if year == 2020 else 20.0},
            {"month": 2, "area_km2": None},
        ]

    monkeypatch.setattr(haor_analysis, "compute_seasonal_cycle", fake_cycle)
    avg = haor_analysis.compute_avg_seasonal_cycle("Tanguar Haor", years=[2020, 2021])
    assert avg[1] == pytest.approx(15.0)
    assert avg[2] is None


def test_run_pipeline_run_crops_exports_matching_schema(monkeypatch, tmp_path):
    """Regression: run_crops() must export crop_stats_2023 list and integrated NDVI yield keys."""
    # Stub heavy optional UI/GIS libraries only if absent in minimal CI test envs.
    for mod_name in ("geemap", "pandas", "matplotlib", "matplotlib.patches", "matplotlib.pyplot"):
        if mod_name not in sys.modules:
            try:
                importlib.import_module(mod_name)
            except ImportError:
                stub = types.ModuleType(mod_name)
                if mod_name == "matplotlib":
                    stub.patches = types.ModuleType("matplotlib.patches")
                    stub.pyplot = types.ModuleType("matplotlib.pyplot")
                monkeypatch.setitem(sys.modules, mod_name, stub)

    import crop_detection
    import run_pipeline

    class _DummyImage:
        def __init__(self, name):
            self.name = name

        def toFloat(self):
            return self

    fake_results = {
        "aman_timeseries": [{"year": 2020, "rice_area_km2": 1200.5}],
        "boro_timeseries": [{"year": 2020, "rice_area_km2": 950.0}],
        "crop_stats_2023": [
            {"class": "Aman Rice", "area_km2": 1100.0},
            {"class": "Boro Rice", "area_km2": 900.0},
        ],
        "ndvi_profile_2023": [{"month": 8, "mean_ndvi": 0.62}],
        "yield_proxies": [
            {
                "year": 2023,
                "season": "aman",
                "mean_integrated_ndvi": 4.25,
                "max_integrated_ndvi": 6.10,
            }
        ],
        "crop_types_2023": {
            "rice": _DummyImage("rice"),
            "crop_type": _DummyImage("crop_type"),
        },
        "cropping_intensity_2023": _DummyImage("intensity"),
        "crop_stress_2023": _DummyImage("stress"),
    }

    csv_exports = {}
    drive_exports = []

    monkeypatch.setattr(cfg, "OUTPUT_DIR", str(tmp_path))
    monkeypatch.setattr(run_pipeline, "init_gee", lambda: None)
    monkeypatch.setattr(run_pipeline, "get_study_area", lambda: "REGION")
    monkeypatch.setattr(run_pipeline, "ensure_output_dir", lambda subdir=None: str(tmp_path))
    monkeypatch.setattr(crop_detection, "run_crop_detection_analysis", lambda region: fake_results)
    monkeypatch.setattr(
        run_pipeline,
        "export_csv",
        lambda data, filename, subdir=None: csv_exports.__setitem__(filename, data),
    )
    monkeypatch.setattr(
        run_pipeline,
        "export_to_drive",
        lambda img, desc, region=None: drive_exports.append(desc),
    )

    run_pipeline.run_crops()

    assert "crop_area_stats_2023.csv" in csv_exports
    assert csv_exports["crop_area_stats_2023.csv"] == [
        {"crop_type": "Aman Rice", "area_km2": 1100.0},
        {"crop_type": "Boro Rice", "area_km2": 900.0},
    ]
    assert csv_exports["yield_proxies.csv"] == [
        {
            "year": 2023,
            "season": "aman",
            "mean_integrated_ndvi": 4.25,
            "max_integrated_ndvi": 6.10,
        }
    ]
    assert set(drive_exports) == {
        "rice_paddy_mask_2023",
        "crop_type_map_2023",
        "cropping_intensity_2023",
        "crop_stress_2023",
    }
