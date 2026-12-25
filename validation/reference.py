"""Ground-truth reference loaders. Each returns {spatial_unit_name: value}."""
import csv as _csv
import math as _math

from bd_benchmarks import (
    load_dghs_division_dengue_cases_2026,
    load_ecs_division_voters,
)
from hies_ground_truth import HIES_HCR_BY_DIVISION


def load_hies_division_hcr(year=2022, line="upl"):
    """Division -> headcount poverty rate (percent), HIES 2022 (BBS)."""
    out = {}
    for division, by_year in HIES_HCR_BY_DIVISION.items():
        rec = by_year.get(year)
        if rec and line in rec:
            out[division] = float(rec[line])
    return out


def load_csv_reference(path, unit_col, value_col):
    """Generic CSV -> {unit: value}. Rejects missing columns, duplicate units, and NaN/Inf."""
    out = {}
    with open(path) as f:
        reader = _csv.DictReader(f)
        if not reader.fieldnames or unit_col not in reader.fieldnames or value_col not in reader.fieldnames:
            raise KeyError(
                f"CSV {path} missing required columns ({unit_col!r}, {value_col!r}); "
                f"found {reader.fieldnames}"
            )
        for row in reader:
            unit = (row[unit_col] or "").strip()
            if not unit:
                raise ValueError(f"empty spatial unit in column {unit_col!r} of {path}")
            if unit in out:
                raise ValueError(f"duplicate spatial unit {unit!r} in {path}")
            val = float(row[value_col])
            if not _math.isfinite(val):
                raise ValueError(f"non-finite value {val!r} for unit {unit!r} in {path}")
            out[unit] = val
    return out


def load_jrc_division_water(year=2020, season_months=(7, 8, 9)):
    """Lazy wrapper around validation.reference_ee.load_jrc_division_water.

    Deferring the `ee` import lets pure-Python reference loaders and offline
    tests run cleanly even when earthengine-api is not installed.
    """
    from validation import reference_ee
    return reference_ee.load_jrc_division_water(year=year, season_months=season_months)


LOADERS = {
    "hies_division_hcr": load_hies_division_hcr,
    "ecs_division_voters": load_ecs_division_voters,
    "dghs_division_dengue_cases_2026": load_dghs_division_dengue_cases_2026,
    "jrc_division_water": load_jrc_division_water,
}
