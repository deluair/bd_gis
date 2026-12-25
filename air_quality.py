"""
Air quality analysis -- Sentinel-5P TROPOMI pollutant mapping for NO2, SO2,
CO, aerosol index, and formaldehyde over Bangladesh (2018-present).
"""
from datetime import datetime

import ee

import config as cfg

# ═══════════════════════════════════════════════════════════════════════════════
# Data Loading
# ═══════════════════════════════════════════════════════════════════════════════

def _get_aerosol_collection(start_date, end_date, region):
    """
    Build QA-filtered, positive-only AAI collection.

    TROPOMI AAI includes negative values for non-absorbing aerosols and cloudy
    conditions. Taking a raw mean biases results negative. Standard fix:
    1. qa_value > 0.5 (standard TROPOMI L3 quality threshold)
    2. AAI > 0 (retain absorbing aerosols only; negatives are a different
       physical phenomenon)
    """
    info = cfg.SENTINEL5P["AEROSOL"]
    col = (
        ee.ImageCollection(info["collection"])
        .filterDate(start_date, end_date)
        .filterBounds(region)
    )

    def _qa_positive_filter(img):
        qa_mask = img.select("qa_value").gt(0.5)
        aai = img.select(info["band"])
        return aai.updateMask(qa_mask.And(aai.gt(0)))

    return col.map(_qa_positive_filter)


def get_pollutant(pollutant, start_date, end_date, region):
    """
    Get Sentinel-5P mean composite for a pollutant over a date range.
    pollutant: one of 'NO2', 'SO2', 'CO', 'AEROSOL', 'HCHO'
    """
    # S5P OFFL products reliable from mid-2018 onward
    start_dt = datetime.strptime(start_date, "%Y-%m-%d") if isinstance(start_date, str) else start_date
    end_dt = datetime.strptime(end_date, "%Y-%m-%d") if isinstance(end_date, str) else end_date
    s5p_min_dt = datetime(2018, 5, 1)
    if end_dt <= s5p_min_dt:
        raise ValueError(
            f"Sentinel-5P data is unavailable before 2018-05-01 "
            f"(requested {start_date} to {end_date})."
        )
    if start_dt < s5p_min_dt:
        print("  WARNING: S5P data before May 2018 is incomplete, clamping start date")
        start_date = "2018-05-01"

    if pollutant == "AEROSOL":
        return _get_aerosol_collection(start_date, end_date, region).mean().clip(region)
    info = cfg.SENTINEL5P[pollutant]
    col = (
        ee.ImageCollection(info["collection"])
        .filterDate(start_date, end_date)
        .filterBounds(region)
    )
    # Apply QA filter for all S5P products
    # NO2: qa_value >= 0.75 (ESA recommended)
    # SO2, CO, HCHO: qa_value >= 0.5 (standard TROPOMI L3 threshold)
    qa_threshold = 0.75 if pollutant == "NO2" else 0.5
    col = col.map(lambda img: img.updateMask(img.select("qa_value").gte(qa_threshold)))
    col = col.select(info["band"])
    return col.mean().clip(region)


def get_no2(start_date, end_date, region):
    """Get tropospheric NO2 column density."""
    return get_pollutant("NO2", start_date, end_date, region)


def get_so2(start_date, end_date, region):
    """Get SO2 column density."""
    return get_pollutant("SO2", start_date, end_date, region)


def get_co(start_date, end_date, region):
    """Get CO column density."""
    return get_pollutant("CO", start_date, end_date, region)


def get_aerosol_index(start_date, end_date, region):
    """Get UV Absorbing Aerosol Index (QA-filtered, positive AAI only)."""
    return get_pollutant("AEROSOL", start_date, end_date, region)


# ═══════════════════════════════════════════════════════════════════════════════
# Analysis
# ═══════════════════════════════════════════════════════════════════════════════

def compute_pollutant_stats(pollutant, start_date, end_date, region, scale=5000):
    """Compute mean, max, and median of a pollutant over a region."""
    image = get_pollutant(pollutant, start_date, end_date, region)
    info = cfg.SENTINEL5P[pollutant]
    band = info["band"]

    stats = image.reduceRegion(
        reducer=ee.Reducer.mean().combine(
            ee.Reducer.max(), sharedInputs=True
        ).combine(
            ee.Reducer.median(), sharedInputs=True
        ),
        geometry=region,
        scale=scale,
        maxPixels=cfg.MAX_PIXELS,
        bestEffort=True,
    )
    return {
        "pollutant": pollutant,
        "period": f"{start_date} to {end_date}",
        "mean": stats.get(f"{band}_mean"),
        "max": stats.get(f"{band}_max"),
        "median": stats.get(f"{band}_median"),
    }


def compute_annual_pollutant_timeseries(pollutant, region, start_year=2019,
                                         end_year=2024, scale=5000):
    """Annual mean pollutant concentration over time."""
    series = []
    for year in range(start_year, end_year + 1):
        try:
            stats = compute_pollutant_stats(
                pollutant, f"{year}-01-01", f"{year}-12-31", region, scale
            )
            stats["year"] = year
            series.append(stats)
        except Exception as e:
            print(f"  {pollutant} {year} skipped: {e}")
    return series


def compute_seasonal_pollutant(pollutant, year, region, scale=5000):
    """Compute pollutant stats by season for a given year."""
    seasons = {
        "winter": (f"{year}-01-01", f"{year}-03-01"),
        "pre_monsoon": (f"{year}-03-01", f"{year}-05-31"),
        "monsoon": (f"{year}-06-01", f"{year}-09-30"),
        "post_monsoon": (f"{year}-10-01", f"{year}-12-31"),
    }
    results = {"year": year, "pollutant": pollutant}
    for season, (start, end) in seasons.items():
        try:
            stats = compute_pollutant_stats(pollutant, start, end, region, scale)
            results[f"{season}_mean"] = stats["mean"]
        except Exception:
            results[f"{season}_mean"] = None
    return results


def compute_urban_pollution(pollutant, year, scale=5500):
    """Compute pollutant levels for each major urban center."""
    results = []
    for city, info in cfg.URBAN_CENTERS.items():
        point = ee.Geometry.Point([info["lon"], info["lat"]])
        city_region = point.buffer(info["radius"])
        try:
            stats = compute_pollutant_stats(
                pollutant, f"{year}-01-01", f"{year}-12-31", city_region, scale
            )
            stats["city"] = city
            stats["year"] = year
            results.append(stats)
        except Exception as e:
            print(f"  {city} {pollutant} skipped: {e}")
    return results


def compute_pollution_hotspots(pollutant, start_date, end_date, region,
                                percentile=90, scale=5000):
    """
    Identify pollution hotspots (pixels above a given percentile).
    Returns binary hotspot mask and threshold value.
    """
    image = get_pollutant(pollutant, start_date, end_date, region)
    info = cfg.SENTINEL5P[pollutant]
    band = info["band"]

    threshold = image.reduceRegion(
        reducer=ee.Reducer.percentile([percentile]),
        geometry=region,
        scale=scale,
        maxPixels=cfg.MAX_PIXELS,
        bestEffort=True,
    )
    # Single-output reducer ee.Reducer.percentile([p]) on a 1-band image returns
    # key `band` (no `_p{p}` suffix); check both keys server-side for safety.
    suffixed_key = f"{band}_p{percentile}"
    raw_thresh = ee.Algorithms.If(
        threshold.contains(suffixed_key),
        threshold.get(suffixed_key),
        threshold.get(band),
    )
    thresh_val = ee.Number(ee.Algorithms.If(raw_thresh, raw_thresh, 0))
    hotspots = image.select(band).gte(thresh_val).rename("hotspot")

    return {
        "hotspots": hotspots,
        "threshold": thresh_val,
        "pollutant": pollutant,
    }


def compute_pollutant_stack(start_date, end_date, region):
    """
    Stack multiple pollutant bands into a single image.

    WARNING: Bands have incomparable units (NO2/SO2/CO in mol/m2,
    AEROSOL in dimensionless AAI). Do not combine arithmetically
    without per-band normalization. This is NOT an AQI.
    """
    no2 = get_no2(start_date, end_date, region).rename("NO2")
    so2 = get_so2(start_date, end_date, region).rename("SO2")
    co = get_co(start_date, end_date, region).rename("CO")
    aer = get_aerosol_index(start_date, end_date, region).rename("Aerosol")
    return no2.addBands([so2, co, aer])


# Backward-compatible alias
compute_aqi_composite = compute_pollutant_stack


# ═══════════════════════════════════════════════════════════════════════════════
# Full Analysis Runner
# ═══════════════════════════════════════════════════════════════════════════════

def run_air_quality_analysis(region):
    """Full air quality analysis pipeline."""
    results = {}

    pollutants = ["NO2", "SO2", "CO", "AEROSOL"]

    start_year = cfg.SENTINEL5P["years"][0] + 1  # Skip partial first year
    end_year = cfg.SENTINEL5P["years"][1]
    print(f"\n  Computing annual pollutant time series ({start_year}-{end_year})...")
    results["timeseries"] = {}
    for p in pollutants:
        print(f"    {p}...")
        results["timeseries"][p] = compute_annual_pollutant_timeseries(
            p, region, start_year=start_year, end_year=end_year
        )

    print("  Computing seasonal patterns for 2023...")
    results["seasonal_2023"] = {}
    for p in pollutants:
        try:
            results["seasonal_2023"][p] = compute_seasonal_pollutant(p, 2023, region)
        except Exception as e:
            print(f"    Seasonal {p} skipped: {e}")

    print("  Computing urban center pollution levels...")
    results["urban_pollution"] = {}
    for p in ["NO2", "SO2"]:
        try:
            results["urban_pollution"][p] = compute_urban_pollution(p, 2023)
        except Exception as e:
            print(f"    Urban {p} skipped: {e}")

    print("  Identifying pollution hotspots...")
    results["hotspots"] = {}
    for p in pollutants:
        try:
            results["hotspots"][p] = compute_pollution_hotspots(
                p, "2023-01-01", "2023-12-31", region
            )
        except Exception as e:
            print(f"    Hotspots {p} skipped: {e}")

    print("  Creating multi-pollutant stack...")
    try:
        results["pollutant_stack"] = compute_pollutant_stack(
            "2023-01-01", "2023-12-31", region
        )
    except Exception as e:
        print(f"    Pollutant stack skipped: {e}")

    return results
