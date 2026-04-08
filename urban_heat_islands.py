#!/usr/bin/env python3
"""
Urban Heat Islands Analysis with Landsat Data
Uses Google Earth Engine with batching to process ALL buildings

This script:
1. Gets all buildings from city choosen OSM data
2. Downloads Landsat 8/9 thermal data from Google Earth Engine
3. Processes ALL buildings using batching (overcomes GEE 2000-point limit)
4. Produces urban heat island analysis with real satellite data
"""

import geopandas as gpd
import osmnx as ox
import pandas as pd
import numpy as np
from pathlib import Path
import json
import ee
import time
import requests
import rasterio
from rasterio.mask import mask as rio_mask
from rasterio.merge import merge as rio_merge
from rasterstats import zonal_stats

# Config ------------------------------------------------------------
CITY = "København, Danmark"
MAX_BUILDINGS = 1000000  # Number of buildings to process (to change if city is very big or if you want to process a subset)
OUTPUT_DIR = Path("results")
OUTPUT_DIR.mkdir(exist_ok=True)
# -------------------------------------------------------------------

# Increase OSM timeout
ox.settings.timeout = 600  # 10 minutes instead of 3 minutes
ox.settings.requests_timeout = 600  # Also set requests timeout

def authenticate_gee():
    """Authenticate with Google Earth Engine"""
    try:
        ee.Initialize()
        print("   ✓ Google Earth Engine authenticated")
        return True
    except Exception as e:
        print(f"   ⚠ GEE authentication failed: {e}")
        print("   → Please run: earthengine authenticate")
        return False

def get_landsat_temperature_gee(city_gdf, buildings_gdf):
    """Get Landsat temperature data using Google Earth Engine and local processing"""

    print("   → Finding best Landsat scene with GEE...")

    if not authenticate_gee():
        raise Exception("GEE authentication required")

    # Define Amsterdam area
    city_geom = city_gdf.iloc[0].geometry
    bounds = city_geom.bounds

    # Create GEE geometry
    region = ee.Geometry.Rectangle([bounds[0], bounds[1], bounds[2], bounds[3]])

    # Get Landsat 8/9 Collection 2 Level 2
    landsat = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2') \
        .merge(ee.ImageCollection('LANDSAT/LC09/C02/T1_L2')) \
        .filterBounds(region) \
        .filterDate('2023-06-01', '2023-08-31') \
        .filter(ee.Filter.lt('CLOUD_COVER', 20)) \
        .sort('CLOUD_COVER') \
        .first()

    # Check if we got an image
    info = landsat.getInfo()
    if not info:
        raise Exception("No suitable Landsat scenes found")

    print(f"   → Found Landsat scene: {info['id']}")

    # Get thermal band
    thermal = landsat.select('ST_B10')

    print("   → Processing all buildings in batches...")

    batch_size = 1500  # Stay well under GEE limit
    all_temperatures = []
    processed_count = 0

    for i in range(0, len(buildings_gdf), batch_size):
        batch = buildings_gdf.iloc[i:i+batch_size]
        print(f"   → Processing batch {i//batch_size + 1}: {len(batch)} buildings")

        # Convert buildings to GEE format
        building_coords = []
        for idx, building in batch.iterrows():
            centroid = building.geometry.centroid
            building_coords.append([centroid.x, centroid.y])

        # Create GEE points
        points = ee.FeatureCollection([
            ee.Feature(ee.Geometry.Point(coord), {'id': j})
            for j, coord in enumerate(building_coords)
        ])

        # Sample temperature values
        samples = thermal.sampleRegions(
            collection=points,
            scale=30,
            geometries=True
        )

        # Get the results
        sample_info = samples.getInfo()
        features = sample_info['features']

        # Extract temperatures
        batch_temps = []
        for feature in features:
            temp = feature['properties'].get('ST_B10', None)
            batch_temps.append(temp if temp is not None else np.nan)

        all_temperatures.extend(batch_temps)
        processed_count += len(batch)

        print(f"   → Batch complete: {len(features)} temperatures extracted")

        # Small delay to be respectful to GEE (reduced for large datasets)
        time.sleep(0.1)

    print(f"   → Total processed: {processed_count} buildings")

    # Add temperatures to all buildings
    buildings_gdf = buildings_gdf.copy()
    buildings_gdf['LST_C'] = all_temperatures

    # Apply temperature scaling (Landsat thermal conversion)
    buildings_gdf['LST_C'] = buildings_gdf['LST_C'] * 0.00341802 + 149.0 - 273.15

    # Remove buildings without temperature data
    valid_buildings = buildings_gdf.dropna(subset=['LST_C'])

    print(f"   → {len(valid_buildings)} buildings with valid temperature data")
    if len(valid_buildings) > 0:
        print(f"   → Temperature range: {valid_buildings['LST_C'].min():.1f}°C - {valid_buildings['LST_C'].max():.1f}°C")

    return valid_buildings

def main():
    print("🌆 Urban Heat Islands Analysis with REAL Landsat Data")
    print(f"City: {CITY}")
    print(f"Buildings: {MAX_BUILDINGS} (all processed with batching)")

    # Get city boundary
    print("\n1. Getting city boundary...")
    city_gdf = ox.geocode_to_gdf(CITY)
    city_geom = city_gdf.iloc[0].geometry
    if city_geom.geom_type == "MultiPolygon":
        city_geom = max(city_geom.geoms, key=lambda g: g.area)

    # Get buildings from OpenStreetMap
    print("\n2. Getting buildings from OpenStreetMap...")

    # Check cache first
    cache_file = Path("cache/buildings_cache.geojson")
    if cache_file.exists():
        try:
            print("   → Using cached building data...")
            buildings = gpd.read_file(cache_file)
            if len(buildings) >= MAX_BUILDINGS:
                buildings = buildings.head(MAX_BUILDINGS)
                print(f"✓ Got {len(buildings)} cached buildings")
            else:
                raise ValueError("Cache too small")
        except:
            print("   → Cache corrupted, downloading fresh data...")
            buildings = ox.features_from_polygon(city_geom, tags={"building": True})
    else:
        buildings = ox.features_from_polygon(city_geom, tags={"building": True})

    buildings = buildings[buildings.geometry.type.isin(["Polygon","MultiPolygon"])].head(MAX_BUILDINGS)

    # Cache the results
    cache_file.parent.mkdir(exist_ok=True)
    buildings.to_file(cache_file, driver="GeoJSON")

    print(f"✓ Got {len(buildings)} buildings")

    # Get Landsat temperature data from Google Earth Engine
    print("\n3. Getting Landsat temperature data...")
    try:
        buildings = get_landsat_temperature_gee(city_gdf, buildings)
        # Add temperature classification for real data
        buildings["lst_bin"] = pd.cut(buildings["LST_C"],
                                    bins=[buildings["LST_C"].min(), buildings["LST_C"].quantile(0.25),
                                          buildings["LST_C"].quantile(0.5), buildings["LST_C"].quantile(0.75),
                                          buildings["LST_C"].max()],
                                    labels=["Q1 (coolest)", "Q2", "Q3", "Q4 (hottest)"])
        data_type = "REAL Landsat (Google Earth Engine)"
    except Exception as e:
        print(f"   ⚠ GEE failed: {e}")
        print("   → Falling back to synthetic data")
        # Fallback to synthetic data
        np.random.seed(42)
        base_temp = 26.0
        urban_heat_effect = np.random.normal(3, 1.5, len(buildings))
        buildings["LST_C"] = base_temp + urban_heat_effect + np.random.normal(0, 2, len(buildings))
        buildings["lst_bin"] = pd.cut(buildings["LST_C"],
                                    bins=[15, 23, 26, 29, 35],
                                    labels=["Cool", "Moderate", "Warm", "Hot"])
        data_type = "Synthetic (GEE failed)"

    # Save results with only essential properties
    print("\n5. Saving results...")

    # Keep only essential properties to reduce file size
    essential_columns = ['building', 'LST_C', 'lst_bin', 'geometry']
    if 'id' in buildings.columns:
        essential_columns.insert(0, 'id')

    # Filter to only essential columns
    buildings_clean = buildings[essential_columns].copy()

    results_path = OUTPUT_DIR / "urban_heat_islands.geojson"
    buildings_clean.to_file(results_path, driver="GeoJSON")

    # Show file size reduction
    original_size = len(buildings)
    print(f"   → Kept only essential properties: {essential_columns}")
    print(f"   → File size optimized for {len(buildings_clean)} buildings")

    summary = {
        "city": CITY,
        "buildings": len(buildings),
        "temp_range": f"{buildings['LST_C'].min():.1f}°C - {buildings['LST_C'].max():.1f}°C",
        "landsat_status": data_type
    }

    with open(OUTPUT_DIR / "summary.json", 'w') as f:
        json.dump(summary, f, indent=2)

    print("✓ Done!")
    print(f"📁 Results in {OUTPUT_DIR}/")
    print(f"🏢 Buildings: {len(buildings)}")
    print(f"🌡️ Temperature: {buildings['LST_C'].min():.1f}°C - {buildings['LST_C'].max():.1f}°C")
    print(f"🛰️ Landsat: {data_type}")

if __name__ == "__main__":
    main()
