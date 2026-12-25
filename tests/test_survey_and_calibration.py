"""Offline unit tests for survey, nutrition, and calibration modules."""
import csv
import gzip
import zipfile

import pytest

import calibrate_poverty
import dhs_health
import dhs_wealth
import hies_food_nutrition
import hies_ground_truth
import ipums_demographics
import ipums_poverty


def test_calibrate_poverty_math():
    assert calibrate_poverty.pearson_r([1, 2, 3, 4], [2, 4, 6, 8]) == pytest.approx(1.0)
    assert calibrate_poverty.pearson_r([1, 1, 1], [1, 2, 3]) == 0
    assert calibrate_poverty.pearson_r([1], [2]) == 0

    slope, intercept = calibrate_poverty.ols_fit([1, 2, 3, 4], [3, 5, 7, 9])
    assert slope == pytest.approx(2.0)
    assert intercept == pytest.approx(1.0)

    zero_slope, mean_y = calibrate_poverty.ols_fit([2, 2, 2], [1, 3, 5])
    assert zero_slope == 0
    assert mean_y == pytest.approx(3.0)


def test_hies_ground_truth_export(tmp_path, monkeypatch):
    assert len(hies_ground_truth.HIES_HCR_BY_DIVISION) == 8
    for div, by_year in hies_ground_truth.HIES_HCR_BY_DIVISION.items():
        assert {2016, 2022} <= set(by_year), f"{div} missing HIES years"

    monkeypatch.setattr(hies_ground_truth, "OUTPUT_DIR", str(tmp_path))
    hies_ground_truth.export_hies_ground_truth()

    expected = [
        "hies_division_hcr.csv",
        "hies_national_hcr_timeseries.csv",
        "hies_division_poverty_gap.csv",
        "hies_division_income.csv",
        "hies_division_facilities.csv",
        "hies_hcr_by_education.csv",
        "hies_hcr_by_land.csv",
    ]
    for name in expected:
        assert (tmp_path / name).exists()


def test_hies_food_nutrition_export(tmp_path, monkeypatch):
    monkeypatch.setattr(hies_food_nutrition, "OUTPUT_DIR", str(tmp_path))
    hies_food_nutrition.export_all()

    expected = [
        "hies_nutrition_timeseries.csv",
        "hies_food_items_2022.csv",
        "hies_expenditure_shares.csv",
        "hies_coicop_expenditure_2022.csv",
        "hies_income_decile_2022.csv",
    ]
    for name in expected:
        assert (tmp_path / name).exists()


def test_dhs_wealth_dct_parsing_and_aggregation(tmp_path):
    # New format: %Nf cumulative widths
    dct_new = tmp_path / "new.DCT"
    dct_new.write_text(
        "dictionary {\n"
        "  long hv005 %8f\n"
        "  byte hv024 %2f\n"
        "  byte hv025 %1f\n"
        "  byte hv270 %1f\n"
        "  long hv271 %7f\n"
        "}\n"
    )
    cols = dhs_wealth.parse_dct(str(dct_new))
    assert cols["hv005"]["start"] == 0 and cols["hv005"]["width"] == 8
    assert cols["hv024"]["start"] == 8 and cols["hv024"]["width"] == 2
    assert cols["hv271"]["start"] == 12 and cols["hv271"]["width"] == 7

    # Old format: explicit 1-indexed start-end
    dct_old = tmp_path / "old.DCT"
    dct_old.write_text("byte hv024 1: 10-11\n")
    old_cols = dhs_wealth.parse_dct(str(dct_old))
    assert old_cols["hv024"]["start"] == 9 and old_cols["hv024"]["width"] == 2

    dat = tmp_path / "sample.DAT"
    # Row 1: weight=1000000 (1.0), div=3 (Dhaka), urban=1, q=5, score=+150000 (1.5)
    # Row 2: weight=3000000 (3.0), div=3 (Dhaka), urban=2, q=1, score=-50000 (-0.5)
    dat.write_text(" 1000000 315 150000\n 3000000 321 -50000\n")

    records = dhs_wealth.extract_wealth_from_dat(str(dat), cols)
    assert len(records) == 2
    agg = dhs_wealth.aggregate_by_division(records)
    assert len(agg) == 1
    row = agg[0]
    assert row["division"] == "Dhaka"
    assert row["households"] == 2
    assert row["quintile_1_pct"] == pytest.approx(75.0)
    assert row["quintile_5_pct"] == pytest.approx(25.0)
    assert row["mean_wealth_score"] == pytest.approx((1.5 * 1.0 + (-0.5) * 3.0) / 4.0)


def test_dhs_health_zip_processing_and_cleanup(tmp_path):
    # Synthetic Kids Recode zip
    kr_zip = tmp_path / "KR.zip"
    with zipfile.ZipFile(kr_zip, "w") as zf:
        zf.writestr(
            "TEST.DCT",
            "long v005 %8f\nbyte v024 %2f\nint hw70 %4f\nint hw71 %4f\nint hw72 %4f\nbyte h11 %1f\n",
        )
        # Child 1: Dhaka, wt=1.0, haz=-250 (stunted), whz=0, waz=-210 (underweight), diarrhea=2 (yes)
        # Child 2: Dhaka, wt=1.0, haz=0, whz=-220 (wasted), waz=0, diarrhea=0 (no)
        zf.writestr(
            "TEST.DAT",
            " 1000000 3-250   0-2102\n 1000000 3   0-220   00\n",
        )

    res = dhs_health.process_kids_recode("KR.zip", "TEST_KR", dhs_dir=str(tmp_path))
    assert len(res) == 1
    assert res[0]["division"] == "Dhaka"
    assert res[0]["stunted_pct"] == pytest.approx(50.0)
    assert res[0]["wasted_pct"] == pytest.approx(50.0)
    assert res[0]["underweight_pct"] == pytest.approx(50.0)
    assert res[0]["diarrhea_pct"] == pytest.approx(50.0)

    # Empty zip without DAT/DCT returns None cleanly without leaking temp dir
    empty_zip = tmp_path / "EMPTY.zip"
    with zipfile.ZipFile(empty_zip, "w") as zf:
        zf.writestr("README.txt", "no data")
    dat_path, col_map, tmpdir = dhs_health.extract_from_zip("EMPTY.zip", dhs_dir=str(tmp_path))
    assert (dat_path, col_map, tmpdir) == (None, None, None)


def test_ipums_poverty_mpi_and_last_household_urban(tmp_path):
    # Single household with known deprivation vector:
    # housing: wall(100=dep), roof(999=ok), toilet(10=dep), electric(2=ok) -> 2/4 = 0.5
    # education: adult lit(2=ok -> lit_dep=0), edattain(2=ok -> educ_dep=0), child in school(2=ok -> school_dep=0) -> 0
    # employment: empstat(1=ok -> 0), labforce(2=ok -> 0) -> 0
    # assets: ownership(2=ok -> 0)
    # MPI = (0.5 + 0 + 0 + 0) / 4 = 0.125
    hh_rows = [
        {
            "YEAR": "2011", "SERIAL": "1", "GEOLEV1": "5001", "GEOLEV2": "500101",
            "URBAN": "1", "HHWT": "10",
            "WALL": "100", "ROOF": "999", "TOILET": "10", "ELECTRIC": "2", "OWNERSHIP": "2",
            "AGE": "30", "LIT": "2", "EDATTAIN": "2", "SCHOOL": "0", "EMPSTAT": "1", "LABFORCE": "2",
        },
        {
            "YEAR": "2011", "SERIAL": "1", "GEOLEV1": "5001", "GEOLEV2": "500101",
            "URBAN": "1", "HHWT": "10",
            "WALL": "100", "ROOF": "999", "TOILET": "10", "ELECTRIC": "2", "OWNERSHIP": "2",
            "AGE": "10", "LIT": "2", "EDATTAIN": "1", "SCHOOL": "2", "EMPSTAT": "0", "LABFORCE": "0",
        },
    ]
    res = ipums_poverty.compute_household_deprivations(hh_rows)
    assert res["housing"] == pytest.approx(0.5)
    assert res["education"] == pytest.approx(0.0)
    assert res["employment"] == pytest.approx(0.0)
    assert res["assets"] == pytest.approx(0.0)
    assert res["mpi"] == pytest.approx(0.125)

    # Regression test: the final household in the stream is urban (URBAN=2);
    # prior code forgot to add urban_weight on the last household flush.
    gz_path = tmp_path / "ipums.csv.gz"
    fieldnames = list(hh_rows[0].keys())
    last_hh = dict(hh_rows[0], SERIAL="2", URBAN="2", HHWT="10")
    with gzip.open(gz_path, "wt", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(hh_rows)
        w.writerow(last_hh)

    out_csv = ipums_poverty.process_ipums(ipums_path=str(gz_path), output_dir=str(tmp_path))
    with open(out_csv) as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1
    assert rows[0]["households"] == "2"
    assert float(rows[0]["urban_pct"]) == pytest.approx(50.0)


def test_ipums_demographics_streaming_and_outputs(tmp_path):
    gz_path = tmp_path / "ipums_demo.csv.gz"
    fieldnames = [
        "YEAR", "GEOLEV1", "GEOLEV2", "PERWT", "AGE", "SEX", "LIT",
        "SCHOOL", "EMPSTAT", "DISABLED", "RELIGION", "URBAN", "MARST", "YRSCHOOL", "FAMSIZE",
    ]
    sample_rows = [
        # Working-age literate employed Muslim urban male
        {"YEAR": "2011", "GEOLEV1": "5001", "GEOLEV2": "500101", "PERWT": "10",
         "AGE": "30", "SEX": "1", "LIT": "2", "SCHOOL": "0", "EMPSTAT": "1",
         "DISABLED": "0", "RELIGION": "4", "URBAN": "2", "MARST": "2", "YRSCHOOL": "10", "FAMSIZE": "4"},
        # School-age Hindu rural female
        {"YEAR": "2011", "GEOLEV1": "5001", "GEOLEV2": "500101", "PERWT": "10",
         "AGE": "10", "SEX": "2", "LIT": "0", "SCHOOL": "2", "EMPSTAT": "0",
         "DISABLED": "0", "RELIGION": "2", "URBAN": "1", "MARST": "1", "YRSCHOOL": "4", "FAMSIZE": "4"},
    ]
    with gzip.open(gz_path, "wt", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(sample_rows)

    ipums_demographics.process(ipums_path=str(gz_path), output_dir=str(tmp_path))

    demo_csv = tmp_path / "ipums_district_demographics.csv"
    assert demo_csv.exists()
    assert (tmp_path / "ipums_age_pyramids.csv").exists()
    assert (tmp_path / "ipums_religion.csv").exists()

    with open(demo_csv) as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1
    r = rows[0]
    assert float(r["population"]) == pytest.approx(20.0)
    assert float(r["male_pct"]) == pytest.approx(50.0)
    assert float(r["dependency_ratio"]) == pytest.approx(100.0)
    assert float(r["literacy_rate"]) == pytest.approx(100.0)
    assert float(r["school_attendance_rate"]) == pytest.approx(100.0)
    assert float(r["employment_rate"]) == pytest.approx(100.0)
    assert float(r["muslim_pct"]) == pytest.approx(50.0)
    assert float(r["hindu_pct"]) == pytest.approx(50.0)
