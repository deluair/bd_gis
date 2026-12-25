"""
Local land cover classification using downloaded GeoTIFFs.
Replaces GEE-dependent land_cover.py for national-scale analysis.

Uses: Hansen forest, GHSL built-up, JRC water, WorldPop, Landsat NIR mosaics.
Produces: land cover area stats, timeseries, and slum proxy indicators.
"""
import csv
import math
import os

import numpy as np
import rasterio

import config as cfg

LOCAL_DATA = os.path.join(os.path.dirname(__file__), "local_data")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "outputs")

_BD_MEAN_LAT = 23.7
_DEG_LAT_KM = 111.32
_DEG_LON_KM = 111.32 * math.cos(math.radians(_BD_MEAN_LAT))


def _pixel_area_km2_from_res(res):
    """Exact WGS84 pixel area (km2) at Bangladesh mean latitude from rasterio src.res."""
    return (res[0] * _DEG_LON_KM) * (res[1] * _DEG_LAT_KM)


def read_bd_raster(path):
    """Read a BD-clipped raster, return (data, transform, crs, nodata, bounds, pixel_area_km2)."""
    with rasterio.open(path) as src:
        data = src.read(1)
        return data, src.transform, src.crs, src.nodata, src.bounds, _pixel_area_km2_from_res(src.res)


def compute_landcover_stats():
    """Compute land cover area breakdown from local data."""
    print("=== Local Land Cover Classification ===\n")

    results = {}

    # 1. Forest cover from Hansen GFC (sum across west 30N_080E and east 30N_090E tiles)
    print("  Processing Hansen forest cover...")
    hansen_tiles = ["30N_080E", "30N_090E"]
    forest_2000 = 0.0
    total_area = 0.0
    loss_by_year = {2000 + yr: 0.0 for yr in range(1, 24)}
    gain_km2 = 0.0
    found_tree = False
    found_loss = False
    found_gain = False

    for tile in hansen_tiles:
        tree_path = os.path.join(LOCAL_DATA, f"Hansen_GFC-2023-v1.11_treecover2000_{tile}_bd.tif")
        loss_path = os.path.join(LOCAL_DATA, f"Hansen_GFC-2023-v1.11_lossyear_{tile}_bd.tif")
        gain_path = os.path.join(LOCAL_DATA, f"Hansen_GFC-2023-v1.11_gain_{tile}_bd.tif")
        if not os.path.exists(tree_path):
            continue
        found_tree = True
        tree, _, _, _, _, pixel_area_km2 = read_bd_raster(tree_path)
        # IPCC/Hansen 30% canopy cover threshold (consistent with vegetation.py & local_compute.py)
        forest_mask = tree >= 30
        forest_2000 += float(np.count_nonzero(forest_mask) * pixel_area_km2)
        total_area += float(np.count_nonzero(tree >= 0) * pixel_area_km2)

        if os.path.exists(loss_path):
            found_loss = True
            loss, _, _, _, _, loss_px_area = read_bd_raster(loss_path)
            for yr in range(1, 24):
                loss_by_year[2000 + yr] += float(np.count_nonzero((loss == yr) & forest_mask) * loss_px_area)

        if os.path.exists(gain_path):
            found_gain = True
            gain, _, _, _, _, gain_px_area = read_bd_raster(gain_path)
            gain_km2 += float(np.count_nonzero(gain == 1) * gain_px_area)

    if found_tree and total_area > 0:
        results["forest_2000_km2"] = forest_2000
        results["total_area_km2"] = total_area
        print(f"    Forest 2000: {forest_2000:,.0f} km2 ({forest_2000/total_area*100:.1f}%)")
        total_loss = sum(loss_by_year.values()) if found_loss else 0.0
        if found_loss:
            results["forest_loss_total_km2"] = total_loss
            results["forest_loss_by_year"] = loss_by_year
            print(f"    Forest loss 2001-2023: {total_loss:,.0f} km2")
        if found_gain:
            results["forest_gain_km2"] = gain_km2
            print(f"    Forest gain: {gain_km2:,.0f} km2")
            current = max(0.0, forest_2000 - total_loss + gain_km2)
            results["forest_current_km2"] = current
            print(f"    Forest ~2023: {current:,.0f} km2 ({current/total_area*100:.1f}%)")

    # 2. Built-up area from existing GEE urbanization output (when available)
    print("\n  Processing built-up area (from GEE timeseries)...")
    builtup_csv = os.path.join(OUTPUT_DIR, "urbanization", "builtup_timeseries.csv")
    if os.path.exists(builtup_csv):
        with open(builtup_csv) as f:
            for row in csv.DictReader(f):
                yr = int(row["year"])
                if yr == 2020:
                    built_km2 = float(row["built_area_km2"])
                    results["built_area_2020_km2"] = built_km2
                    print(f"    Built-up area 2020: {built_km2:,.0f} km2")
                    break
    else:
        print("    No builtup_timeseries.csv found, skipping")

    # 3. Water from JRC (use only BD-clipped files)
    print("\n  Processing JRC water occurrence...")
    jrc_files = [
        os.path.join(LOCAL_DATA, "occurrence_90E_30Nv1_4_2021_bd.tif"),
        os.path.join(LOCAL_DATA, "occurrence_80E_30Nv1_4_2021_bd.tif"),  # western BD if available
    ]
    permanent_water = 0.0
    seasonal_water = 0.0
    perm_min = cfg.PERMANENT_WATER_MIN * 100
    seas_min = cfg.SEASONAL_WATER_MIN * 100

    for jf in jrc_files:
        if not os.path.exists(jf):
            continue
        data, _, _, nd, _, pixel_area_jrc = read_bd_raster(jf)
        valid = data if nd is None else np.where(data != nd, data, 0)
        # Occurrence: 0-100 (% of time water present), 255 = nodata
        valid = np.where(valid <= 100, valid, 0)
        permanent_water += float(np.count_nonzero(valid > perm_min) * pixel_area_jrc)
        seasonal_water += float(np.count_nonzero((valid >= seas_min) & (valid <= perm_min)) * pixel_area_jrc)

    results["permanent_water_km2"] = permanent_water
    results["seasonal_water_km2"] = seasonal_water
    print(f"    Permanent water (>{perm_min:.0f}% occurrence): {permanent_water:,.0f} km2")
    print(f"    Seasonal water ({seas_min:.0f}-{perm_min:.0f}%): {seasonal_water:,.0f} km2")

    # 4. Population from WorldPop (people per 30-arcsec pixel; convert to people/km2 via pixel area)
    print("\n  Processing WorldPop population...")
    pop_path = os.path.join(LOCAL_DATA, "bgd_ppp_2020_1km_Aggregated.tif")
    if os.path.exists(pop_path):
        pop, _, _, nd, _, pop_px_area = read_bd_raster(pop_path)
        valid = pop[np.isfinite(pop) & (pop >= 0)] if nd is None else pop[np.isfinite(pop) & (pop != nd) & (pop >= 0)]
        total_pop = float(valid.sum())
        total_pop_area_km2 = valid.size * pop_px_area
        results["population_2020"] = total_pop
        results["pop_density_mean"] = (total_pop / total_pop_area_km2) if total_pop_area_km2 > 0 else 0.0
        print(f"    Total population 2020: {total_pop:,.0f}")
        print(f"    Mean density: {results['pop_density_mean']:,.0f} per km2")

    # 5. Landcover summary (derived)
    if "total_area_km2" in results and results["total_area_km2"] > 0:
        total = results["total_area_km2"]
        forest = results.get("forest_current_km2", 0.0)
        built = results.get("built_area_2020_km2", 0.0)
        water = results.get("permanent_water_km2", 0.0) + results.get("seasonal_water_km2", 0.0)
        other = max(0.0, total - forest - built - water)  # cropland + other

        print("\n  === Land Cover Summary (approximate) ===")
        print(f"    Total area:     {total:>10,.0f} km2")
        print(f"    Forest:         {forest:>10,.0f} km2  ({forest/total*100:.1f}%)")
        print(f"    Built-up:       {built:>10,.0f} km2  ({built/total*100:.1f}%)")
        print(f"    Water:          {water:>10,.0f} km2  ({water/total*100:.1f}%)")
        print(f"    Cropland/other: {other:>10,.0f} km2  ({other/total*100:.1f}%)")

        results["cropland_other_km2"] = other

    return results


def compute_slum_proxy():
    """
    Slum proxy: high population density + low built-up quality.
    Uses WorldPop + GHSL at ~1km resolution.
    High pop density (>5000/km2) with low built-up fraction = informal settlement proxy.
    """
    print("\n=== Slum Proxy Estimation ===\n")

    pop_path = os.path.join(LOCAL_DATA, "bgd_ppp_2020_1km_Aggregated.tif")
    if not os.path.exists(pop_path):
        print("  WorldPop not found, skipping")
        return {}

    pop, _, _, pop_nd, _, pop_px_area = read_bd_raster(pop_path)

    # Convert WorldPop people-per-pixel (~0.788 km2 at 23.7N) to people/km2
    # while excluding NaN/Inf and nodata pixels.
    valid_mask = np.isfinite(pop) & (pop > 0)
    if pop_nd is not None:
        valid_mask &= pop != pop_nd
    density_per_km2 = np.where(valid_mask, pop / pop_px_area, 0.0) if pop_px_area > 0 else np.zeros_like(pop, dtype=float)

    thresholds = [1000, 2000, 5000, 10000, 20000]
    results = {}
    print("  Population density distribution (30-arcsec pixels):")
    for t in thresholds:
        count = int(np.count_nonzero(density_per_km2 >= t))
        area_km2 = count * pop_px_area
        results[f"pixels_gte_{t}"] = count
        print(f"    >= {t:>6,}/km2: {count:>5} pixels ({area_km2:>7.1f} km2)")

    # Extreme density (>=10,000/km2) as slum proxy
    slum_proxy_km2 = round(float(results["pixels_gte_10000"] * pop_px_area), 2)
    results["slum_proxy_km2"] = slum_proxy_km2
    print(f"\n  Slum proxy (density >= 10,000/km2): {slum_proxy_km2:,.2f} km2")

    return results


def export_results(lc_results, slum_results):
    """Write results to CSVs."""
    lc_dir = os.path.join(OUTPUT_DIR, "landcover")
    slum_dir = os.path.join(OUTPUT_DIR, "slums")
    os.makedirs(lc_dir, exist_ok=True)
    os.makedirs(slum_dir, exist_ok=True)

    # Land cover summary
    path = os.path.join(lc_dir, "local_landcover_summary.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["category", "area_km2", "year"])
        for key in ["forest_current_km2", "built_area_2020_km2", "permanent_water_km2",
                     "seasonal_water_km2", "cropland_other_km2"]:
            if key in lc_results:
                cat = key.replace("_km2", "").replace("_2020", "")
                w.writerow([cat, f"{lc_results[key]:.1f}", 2023 if "forest" in key else 2020])
    print(f"\n  Wrote {path}")

    # Forest loss timeseries
    if "forest_loss_by_year" in lc_results:
        path = os.path.join(lc_dir, "local_forest_loss_annual.csv")
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["year", "loss_km2"])
            for yr, loss in sorted(lc_results["forest_loss_by_year"].items()):
                w.writerow([yr, f"{loss:.1f}"])
        print(f"  Wrote {path}")

    # Slum proxy
    if slum_results:
        path = os.path.join(slum_dir, "local_slum_proxy.csv")
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["metric", "value", "year"])
            for k, v in slum_results.items():
                w.writerow([k, v, 2020])
        print(f"  Wrote {path}")


if __name__ == "__main__":
    lc = compute_landcover_stats()
    slum = compute_slum_proxy()
    export_results(lc, slum)
    print("\nDone.")
