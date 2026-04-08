# 🌡️ Urban Heat Islands — Copenhagen

Spatial analysis of urban heat islands in Copenhagen using **real Landsat 8/9 satellite thermal data** from Google Earth Engine, building footprints from OpenStreetMap, and Python geospatial tools.

![Python](https://img.shields.io/badge/Python-3.9-blue) ![GEE](https://img.shields.io/badge/Google%20Earth%20Engine-enabled-green) ![License](https://img.shields.io/badge/license-MIT-lightgrey)

---

## 📸 Output

> *Interactive map showing surface temperature per building across Copenhagen — from coolest (blue) to hottest (red).*

![Image](https://github.com/user-attachments/assets/573e1dc9-53c4-403b-a023-d0d34283cf08)
---

## 🛰️ What it does

1. Downloads all building footprints for Copenhagen from **OpenStreetMap** using OSMnx
2. Fetches **Landsat 8/9 Collection 2 Level 2** thermal imagery from **Google Earth Engine**
3. Extracts land surface temperature (LST) for each building using batch processing (overcomes GEE's 2000-point limit)
4. Classifies buildings into heat quartiles (Q1 coolest → Q4 hottest)
5. Exports results as a GeoJSON for visualization in tools like **Kepler.gl** or **Folium**

---

## 🗺️ Example Results

| Metric | Value |
|--------|-------|
| City | Copenhagen, Denmark |
| Buildings processed | ~47,000 |
| Landsat scene | LC08_194021_20250701 |
| Temperature range | 17.8°C – 39.2°C |
| Data source | REAL Landsat (Google Earth Engine) |

---

## 🧰 Tech Stack

- **Python 3.9**
- [OSMnx](https://osmnx.readthedocs.io/) — OpenStreetMap building data
- [Google Earth Engine Python API](https://developers.google.com/earth-engine/guides/python_install) — Landsat satellite imagery
- [GeoPandas](https://geopandas.org/) — geospatial data processing
- [Rasterio](https://rasterio.readthedocs.io/) — raster data handling
- [Folium](https://python-visualization.github.io/folium/) — interactive map visualization

---

## ⚙️ Setup

### 1. Clone the repo
```bash
git clone https://github.com/krzysztt0/urban-heat-islands-copenhagen.git
cd urban-heat-islands-copenhagen
```

### 2. Create a conda environment
```bash
conda create -n mapa python=3.9
conda activate mapa
conda install -c conda-forge geopandas osmnx shapely matplotlib
pip install -r requirements.txt
```

### 3. Authenticate Google Earth Engine
```bash
earthengine authenticate
```
Then create a project at [https://code.earthengine.google.com](https://code.earthengine.google.com) and add your project ID to the script:
```python
ee.Initialize(project='your-gee-project-id')
```

### 4. Run the analysis
```bash
jupyter notebook
```
Open the notebook and run all cells.

---

## 📁 Output Files

| File | Description |
|------|-------------|
| `results/urban_heat_islands.geojson` | Building polygons with LST temperature values |
| `results/summary.json` | Summary statistics of the run |
| `results/heat_map.html` | Interactive Folium map |

---

## 🔧 Configuration

At the top of the script you can change:
```python
CITY = "Copenhagen, Denmark"   # Any city name
MAX_BUILDINGS = 50000          # Limit for large cities
```

---

## 📜 Credits

- Based on [maphub-tutorials](https://github.com/maphub-co/maphub-tutorials) by MapHub
- Landsat data courtesy of the U.S. Geological Survey, accessed via Google Earth Engine

---

## 👤 Author

**Krzysztof Marcinkiewicz**  
[@krzysztt0](https://github.com/krzysztt0)
# urban-heat-islands-copenhagen
