# Part 1 — Data Pipeline

Generates Hat Yai terrain data, flood zones, vulnerable registry, and runs the Fuzzy Logic engine.

## Run

```bash
pip install pandas numpy scikit-learn scikit-fuzzy geopandas shapely osmnx requests
python 01_generate_data.py   # generates data/
python 02_fuzzy_routing.py   # scores all road segments
python 03_route_calculator.py # finds routes + vulnerability scores → output/
```

## Files

| File | Description |
|---|---|
| `01_generate_data.py` | Generates Hat Yai synthetic dataset with real geography |
| `01_download_osm.py` | Download real OSM data (run locally with internet access) |
| `02_fuzzy_routing.py` | Fuzzy Logic engine — scores every road per user mobility profile |
| `03_route_calculator.py` | Route finder + vulnerability scoring → output files |

## Output files (fed to Part 2)

| File | Contents |
|---|---|
| `output/dashboard_data.json` | All data for rescue dashboard |
| `output/offline_packages.json` | Per-user offline route packages |
| `output/priority_queue.json` | Rescue priority queue |
| `output/road_scores.json` | Fuzzy Logic scores per user per road |

## GeoLibre-inspired dashboard data (Time Slider · Hot Spot · 3D Buildings)

รันตามลำดับหลังจาก 3 สคริปต์หลัก:

```bash
pip install requests shapely numpy pytest xgboost
python 01b_download_buildings.py   # ตึกจาก OSM Overpass (มี fallback ใน data/)
python 04_generate_timeline.py     # เหตุการณ์น้ำท่วมจำลอง 24 ชม. + สถานะตึกราย step
python 05_hotspot_analysis.py      # Emerging Hot Spot (Getis-Ord Gi*) บน space-time cube
python 07_train_flood_model.py     # Train XGBoost flood forecaster, models saved in models/
python 08_route_explanations.py    # Fuzzy route explanations for user demo profiles
python 06_embed_dashboard.py       # ฝังผลทั้งหมดลง part3-dashboard/dashboard.html
python -m pytest tests -v          # unit tests ของ pipeline
```

ผลลัพธ์ฝังใน `dashboard.html` ระหว่าง `/* @GEN:...:BEGIN */ ... /* @GEN:...:END */` — เปิดไฟล์เดียวใช้งานได้ ไม่ต้องมี server

## Replace with real data

1. Download GISDRA flood zones from `gistda.or.th`
2. Process Thailand contour lines in QGIS → export slope per road
3. Replace files in `data/` and re-run scripts 02 + 03
