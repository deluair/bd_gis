"""
Crop detection and agricultural monitoring – multi-season crop type mapping,
rice phenology tracking, crop calendar analysis, yield estimation proxies,
and food security indicators for Bangladesh.

Bangladesh crop calendar:
  - Aman rice (monsoon): Jun–Nov (transplanted Jul, harvested Nov–Dec)
  - Boro rice (dry irrigated): Dec–May (transplanted Jan, harvested Apr–May)
  - Aus rice (pre-monsoon): Mar–Aug (transplanted Apr, harvested Jul–Aug)
  - Wheat: Nov–Mar
  - Jute: Apr–Aug
  - Vegetables/pulses: Oct–Mar (rabi season)
"""
import ee

import config as cfg

# ═══════════════════════════════════════════════════════════════════════════════
# Spectral Indices for Crop Detection
# ═══════════════════════════════════════════════════════════════════════════════

def compute_lswi(image):
    """Land Surface Water Index = (NIR - SWIR1) / (NIR + SWIR1). High in flooded paddies."""
    return image.normalizedDifference(["nir", "swir1"]).rename("lswi")


def compute_gcvi(image):
    """Green Chlorophyll Vegetation Index = (NIR / Green) - 1. Sensitive to chlorophyll.
    Not used internally; available for external modules and ad-hoc analysis."""
    nir = image.select("nir")
    # Guard against zero or negative surface reflectance in Landsat C2 L2 dark pixels
    green = image.select("green").max(ee.Image.constant(0.001))
    return nir.divide(green).subtract(1).rename("gcvi")


def compute_ndvi(image):
    """NDVI = (NIR - Red) / (NIR + Red)."""
    return image.normalizedDifference(["nir", "red"]).rename("ndvi")


def compute_evi(image):
    """Enhanced Vegetation Index.
    Not used internally; available for external modules and ad-hoc analysis."""
    nir = image.select("nir")
    red = image.select("red")
    blue = image.select("blue")
    return nir.subtract(red).multiply(2.5).divide(
        nir.add(red.multiply(6)).subtract(blue.multiply(7.5)).add(1)
    ).rename("evi")


# ═══════════════════════════════════════════════════════════════════════════════
# Rice Detection
# ═══════════════════════════════════════════════════════════════════════════════

def detect_rice_paddy(year, season, region):
    """
    Detect rice paddy fields using flooding + greening phenology.
    Rice paddies show: high LSWI (flooded) → high NDVI (vegetated) → low NDVI (harvest).

    season: 'aman' (monsoon rice), 'boro' (dry rice), 'aus' (pre-monsoon rice)
    """
    from data_acquisition import get_landsat_collection, make_composite

    if season == "aman":
        # Transplanting: Jul-Aug (flooded), Peak: Sep-Oct, Harvest: Nov-Dec
        flood_start, flood_end = f"{year}-07-01", f"{year}-09-01"
        peak_start, peak_end = f"{year}-09-01", f"{year}-11-01"
        harvest_start, harvest_end = f"{year}-11-01", f"{year + 1}-01-01"
    elif season == "boro":
        # Transplanting: Jan-Feb (flooded), Peak: Mar-Apr, Harvest: mid-Apr to May
        flood_start, flood_end = f"{year}-01-01", f"{year}-03-01"
        peak_start, peak_end = f"{year}-03-01", f"{year}-04-16"
        harvest_start, harvest_end = f"{year}-04-16", f"{year}-06-01"
    elif season == "aus":
        # Transplanting: Apr-May, Peak: Jun-mid Jul, Harvest: mid-Jul to Aug
        flood_start, flood_end = f"{year}-04-01", f"{year}-06-01"
        peak_start, peak_end = f"{year}-06-01", f"{year}-07-16"
        harvest_start, harvest_end = f"{year}-07-16", f"{year}-09-01"
    else:
        raise ValueError(f"Unknown rice season: {season}")

    # Get composites for each phase
    # WARNING: Jul-Aug composites during Bangladesh monsoon may have very few
    # cloud-free observations. LSWI-based flood detection on sparse composites
    # is unreliable. Consider using SAR (Sentinel-1) for monsoon water detection.
    try:
        flood_col = get_landsat_collection(flood_start, flood_end, region)
        flood_count = flood_col.size().getInfo()
        if flood_count < 3:
            print(f"  WARNING: Only {flood_count} cloud-free images for {season} flood phase "
                  f"({flood_start} to {flood_end}). Composite may be unreliable.")
        flood_comp = make_composite(flood_col)
    except Exception:
        return None

    try:
        peak_col = get_landsat_collection(peak_start, peak_end, region)
        peak_comp = make_composite(peak_col)
    except Exception:
        return None

    # Flooding phase: high LSWI (> 0) indicates standing water
    lswi_flood = compute_lswi(flood_comp)
    flooded = lswi_flood.gt(0)

    # Peak phase: high NDVI (> 0.4) indicates active vegetation
    ndvi_peak = compute_ndvi(peak_comp)
    vegetated = ndvi_peak.gt(0.4)

    # Harvest / senescence check (Xiao et al. 2005/2006): confirm post-peak NDVI
    # decline (> 0.05) to exclude perennial evergreen trees/orchards. Falls back
    # gracefully if the harvest window has no cloud-free imagery.
    rice = flooded.And(vegetated)
    try:
        harvest_col = get_landsat_collection(harvest_start, harvest_end, region)
        if harvest_col.size().getInfo() > 0:
            harvest_comp = make_composite(harvest_col)
            ndvi_harvest = compute_ndvi(harvest_comp)
            senesced = ndvi_peak.subtract(ndvi_harvest).gt(0.05)
            rice = rice.And(senesced)
    except Exception as e:
        print(f"  WARNING: harvest senescence check skipped for {season} {year}: {e}")

    return rice.rename("rice_paddy")


def compute_rice_area(year, season, region, scale=30):
    """Compute rice paddy area in km2."""
    rice = detect_rice_paddy(year, season, region)
    if rice is None:
        return None

    area = rice.multiply(ee.Image.pixelArea()).reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=region,
        scale=scale,
        maxPixels=cfg.MAX_PIXELS,
        bestEffort=True,
    )
    return {
        "year": year,
        "season": season,
        "rice_area_km2": ee.Number(area.get("rice_paddy")).divide(1e6),
    }


def compute_rice_timeseries(region, season="aman", start_year=2000, end_year=2024, step=2):
    """Track rice area over time for a specific season."""
    series = []
    for year in range(start_year, end_year + 1, step):
        try:
            result = compute_rice_area(year, season, region)
            if result:
                series.append(result)
        except Exception as e:
            print(f"  Rice {season} {year} skipped: {e}")
    return series


# ═══════════════════════════════════════════════════════════════════════════════
# Multi-Crop Classification
# ═══════════════════════════════════════════════════════════════════════════════

def classify_crop_types(year, region):
    """
    Classify major crop types using Dynamic World + seasonal NDVI phenology.
    Returns: rice, other_crops, fallow, and non-agricultural masks.
    """
    from land_cover import get_dynamic_world

    # Get annual Dynamic World for cropland baseline
    dw = get_dynamic_world(f"{year}-01-01", f"{year}-12-31", region)
    cropland = dw.eq(4)  # crops class

    # Detect rice (aman + boro + aus)
    aman_rice = detect_rice_paddy(year, "aman", region)
    boro_rice = detect_rice_paddy(year, "boro", region)
    aus_rice = detect_rice_paddy(year, "aus", region)

    # Unmask each seasonal rice layer to 0 before .Or() so monsoon cloud masks
    # in one season do not wipe out detections from other seasons or other_crops.
    rice_any = ee.Image.constant(0).rename("rice")
    if aman_rice is not None:
        rice_any = rice_any.Or(aman_rice.unmask(0))
    if boro_rice is not None:
        rice_any = rice_any.Or(boro_rice.unmask(0))
    if aus_rice is not None:
        rice_any = rice_any.Or(aus_rice.unmask(0))

    # Other crops = cropland but not rice
    other_crops = cropland.And(rice_any.Not()).rename("other_crops")

    # Encode all 8 disjoint combinations via 3-bit seasonal bitmask (aman=1, boro=2, aus=4):
    #   0=Non-crop, 1=Aman, 2=Boro, 3=Aman+Boro, 4=Aus, 5=Aus+Aman,
    #   6=Aus+Boro, 7=Aus+Aman+Boro (triple-cropped), 8=Other Crops
    # Bitmask encoding avoids precedence overwrites between double/triple crops.
    aman_bit = aman_rice.unmask(0).gt(0).toInt() if aman_rice is not None else ee.Image.constant(0).toInt()
    boro_bit = boro_rice.unmask(0).gt(0).toInt().multiply(2) if boro_rice is not None else ee.Image.constant(0).toInt()
    aus_bit = aus_rice.unmask(0).gt(0).toInt().multiply(4) if aus_rice is not None else ee.Image.constant(0).toInt()

    classified = aman_bit.add(boro_bit).add(aus_bit).rename("crop_type")
    classified = classified.where(other_crops, 8)

    return {
        "crop_type": classified,
        "rice": rice_any,
        "cropland": cropland,
        "other_crops": other_crops,
    }


def compute_crop_area_stats(year, region, scale=100):
    """Compute area statistics for each crop type."""
    result = classify_crop_types(year, region)
    if result is None:
        return None

    classified = result["crop_type"]
    classes = {
        0: "Non-crop", 1: "Aman Rice", 2: "Boro Rice", 3: "Aman+Boro Rice",
        4: "Aus Rice", 5: "Aus+Aman Rice", 6: "Aus+Boro Rice",
        7: "Aus+Aman+Boro Rice", 8: "Other Crops",
    }
    stats = []
    for val, name in classes.items():
        mask = classified.eq(val)
        area = mask.multiply(ee.Image.pixelArea()).reduceRegion(
            reducer=ee.Reducer.sum(), geometry=region,
            scale=scale, maxPixels=cfg.MAX_PIXELS, bestEffort=True,
        )
        stats.append({
            "class": name,
            "area_km2": ee.Number(area.get("crop_type")).divide(1e6),
        })
    return stats


# ═══════════════════════════════════════════════════════════════════════════════
# Crop Health & Yield Proxy
# ═══════════════════════════════════════════════════════════════════════════════

def compute_crop_ndvi_profile(year, region, scale=1000):
    """
    Compute monthly NDVI profile for croplands to track growing season.
    Returns 12-month NDVI values averaged over cropland areas.
    """
    from land_cover import get_esa_worldcover
    try:
        wc = get_esa_worldcover(min(year, 2021), region)  # clamp to available years
        cropland = wc.eq(40)  # ESA WorldCover cropland class
    except Exception:
        cropland = None

    from vegetation import _mask_modis_vi_quality

    profile = []
    for month in range(1, 13):
        end_month = month + 1 if month < 12 else 1
        end_year = year if month < 12 else year + 1
        try:
            col = (
                ee.ImageCollection(cfg.MODIS_NDVI["collection"])
                .filterDate(f"{year}-{month:02d}-01", f"{end_year}-{end_month:02d}-01")
                .filterBounds(region)
                .map(_mask_modis_vi_quality)
                .select(cfg.MODIS_NDVI["ndvi_band"])
            )
            ndvi = col.mean().multiply(cfg.MODIS_NDVI["scale_factor"]).clip(region)
            if cropland is not None:
                ndvi = ndvi.updateMask(cropland)

            stats = ndvi.reduceRegion(
                reducer=ee.Reducer.mean(), geometry=region,
                scale=scale, maxPixels=cfg.MAX_PIXELS, bestEffort=True,
            )
            profile.append({
                "month": month,
                "mean_ndvi": stats.get("NDVI"),
            })
        except Exception:
            profile.append({"month": month, "mean_ndvi": None})
    return profile


def compute_yield_proxy(year, season, region, scale=1000):
    """
    Compute crop yield proxy using peak-season integrated NDVI.
    Higher cumulative NDVI during growing season correlates with higher yields.
    """
    from vegetation import _mask_modis_vi_quality

    if season == "aman":
        start, end = f"{year}-08-01", f"{year}-12-01"
    elif season == "boro":
        start, end = f"{year}-02-01", f"{year}-05-16"
    elif season == "aus":
        start, end = f"{year}-04-01", f"{year}-09-01"
    else:
        start, end = f"{year}-01-01", f"{year + 1}-01-01"

    col = (
        ee.ImageCollection(cfg.MODIS_NDVI["collection"])
        .filterDate(start, end)
        .filterBounds(region)
        .map(_mask_modis_vi_quality)
        .select(cfg.MODIS_NDVI["ndvi_band"])
    )
    # Sum of NDVI values = proxy for cumulative biomass production
    integrated_ndvi = col.sum().multiply(cfg.MODIS_NDVI["scale_factor"]).clip(region)

    stats = integrated_ndvi.reduceRegion(
        reducer=ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True),
        geometry=region,
        scale=scale,
        maxPixels=cfg.MAX_PIXELS,
        bestEffort=True,
    )
    return {
        "year": year,
        "season": season,
        "mean_integrated_ndvi": stats.get("NDVI_mean"),
        "max_integrated_ndvi": stats.get("NDVI_max"),
    }


def compute_crop_stress(year, region, scale=1000):
    """
    Detect crop stress using NDVI anomaly during peak growing season.
    Compares current year to long-term mean (2000-2020).
    """
    from vegetation import _mask_modis_vi_quality

    # Current year peak NDVI (aman season: Aug-Oct, QA-masked)
    current = (
        ee.ImageCollection(cfg.MODIS_NDVI["collection"])
        .filterDate(f"{year}-08-01", f"{year}-11-01")
        .filterBounds(region)
        .map(_mask_modis_vi_quality)
        .select(cfg.MODIS_NDVI["ndvi_band"])
        .mean()
        .multiply(cfg.MODIS_NDVI["scale_factor"])
        .clip(region)
    )

    # Long-term mean for same period (exclude analysis year to avoid self-inclusion)
    lt_images = []
    baseline_years = [y for y in range(2000, 2021) if y != year]
    for y in baseline_years:
        img = (
            ee.ImageCollection(cfg.MODIS_NDVI["collection"])
            .filterDate(f"{y}-08-01", f"{y}-11-01")
            .filterBounds(region)
            .map(_mask_modis_vi_quality)
            .select(cfg.MODIS_NDVI["ndvi_band"])
            .mean()
        )
        lt_images.append(img)
    lt_mean = ee.ImageCollection(lt_images).mean().multiply(
        cfg.MODIS_NDVI["scale_factor"]
    ).clip(region)

    anomaly = current.subtract(lt_mean).rename("crop_stress")
    # Negative = stress (below normal), positive = above normal
    return anomaly


# ═══════════════════════════════════════════════════════════════════════════════
# Cropping Intensity
# ═══════════════════════════════════════════════════════════════════════════════

def compute_cropping_intensity(year, region, scale=250):
    """
    Estimate cropping intensity (number of harvests per year).
    Uses NDVI peak counting: each NDVI rise-fall cycle = one crop cycle.
    Simplified: count months with NDVI > 0.4 threshold.
    """
    from vegetation import _mask_modis_vi_quality

    high_ndvi_months = ee.Image.constant(0).rename("intensity")
    for month in range(1, 13):
        end_month = month + 1 if month < 12 else 1
        end_year = year if month < 12 else year + 1
        try:
            ndvi = (
                ee.ImageCollection(cfg.MODIS_NDVI["collection"])
                .filterDate(f"{year}-{month:02d}-01", f"{end_year}-{end_month:02d}-01")
                .filterBounds(region)
                .map(_mask_modis_vi_quality)
                .select(cfg.MODIS_NDVI["ndvi_band"])
                .mean()
                .multiply(cfg.MODIS_NDVI["scale_factor"])
            )
            high_ndvi_months = high_ndvi_months.add(ndvi.gt(0.4).unmask(0))
        except Exception as e:
            print(f"  Cropping intensity {year}-{month:02d} skipped: {e}")

    # Mask to cropland before computing cropping intensity
    try:
        from land_cover import get_esa_worldcover
        cropland_mask = get_esa_worldcover(min(year, 2021), region).eq(40)
        high_ndvi_months = high_ndvi_months.updateMask(cropland_mask)
    except Exception as e:
        print(f"  WARNING: cropland mask unavailable for cropping intensity ({e})")

    # Approximate crop cycles: 3-4 months = single crop, 6-8 = double, 9+ = triple
    intensity = (
        ee.Image.constant(0).rename("cropping_intensity")
        .where(high_ndvi_months.gte(3).And(high_ndvi_months.lt(6)), 1)
        .where(high_ndvi_months.gte(6).And(high_ndvi_months.lt(9)), 2)
        .where(high_ndvi_months.gte(9), 3)
        .updateMask(high_ndvi_months.mask())
    ).clip(region)

    return intensity


# ═══════════════════════════════════════════════════════════════════════════════
# Full Analysis Runner
# ═══════════════════════════════════════════════════════════════════════════════

def run_crop_detection_analysis(region):
    """Full crop detection and agricultural monitoring pipeline."""
    results = {}

    print("\n  Detecting aman rice area time series...")
    results["aman_timeseries"] = compute_rice_timeseries(region, "aman", step=3)

    print("  Detecting boro rice area time series...")
    results["boro_timeseries"] = compute_rice_timeseries(region, "boro", step=3)

    print("  Classifying crop types for 2023...")
    try:
        results["crop_types_2023"] = classify_crop_types(2023, region)
    except Exception as e:
        print(f"    Crop classification skipped: {e}")

    print("  Computing crop area statistics...")
    try:
        results["crop_stats_2023"] = compute_crop_area_stats(2023, region)
    except Exception as e:
        print(f"    Crop stats skipped: {e}")

    print("  Computing monthly NDVI crop profile 2023...")
    try:
        results["ndvi_profile_2023"] = compute_crop_ndvi_profile(2023, region)
    except Exception as e:
        print(f"    NDVI profile skipped: {e}")

    print("  Computing yield proxies...")
    results["yield_proxies"] = []
    for year in [2018, 2020, 2022, 2023]:
        for season in ["aman", "boro"]:
            try:
                results["yield_proxies"].append(compute_yield_proxy(year, season, region))
            except Exception as e:
                print(f"    Yield proxy {year} {season} skipped: {e}")

    print("  Detecting crop stress 2023...")
    try:
        results["crop_stress_2023"] = compute_crop_stress(2023, region)
    except Exception as e:
        print(f"    Crop stress skipped: {e}")

    print("  Computing cropping intensity 2023...")
    try:
        results["cropping_intensity_2023"] = compute_cropping_intensity(2023, region)
    except Exception as e:
        print(f"    Cropping intensity skipped: {e}")

    return results
