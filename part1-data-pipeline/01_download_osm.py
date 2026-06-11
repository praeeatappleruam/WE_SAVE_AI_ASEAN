"""
WE SAVE — Step 1: Download Hat Yai road network from OpenStreetMap
Covers: walkable roads, sidewalks, paths for vulnerable user routing
"""

import osmnx as ox
import geopandas as gpd
import json
import os

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Hat Yai bounding box
# North: 7.05, South: 6.98, East: 100.49, West: 100.42
HATYAI_BBOX = (7.05, 6.98, 100.49, 100.42)  # north, south, east, west
HATYAI_PLACE = "Hat Yai, Songkhla, Thailand"

print("=" * 60)
print("WE SAVE — Step 1: Downloading Hat Yai OSM Data")
print("=" * 60)

# ── 1. Download walkable road network ──────────────────────────
print("\n[1/4] Downloading walkable road network...")
try:
    G = ox.graph_from_bbox(
        bbox=HATYAI_BBOX,
        network_type='walk',
        retain_all=True
    )
    print(f"  ✅ Downloaded {len(G.nodes)} nodes, {len(G.edges)} edges")

    # Convert to GeoDataFrame
    nodes, edges = ox.graph_to_gdfs(G)

    # Keep relevant columns
    edge_cols = ['geometry', 'length', 'name', 'highway',
                 'surface', 'width', 'maxspeed', 'oneway']
    edges_clean = edges[[c for c in edge_cols if c in edges.columns]].copy()
    edges_clean = edges_clean.reset_index()

    # Save
    edges_path = os.path.join(OUTPUT_DIR, 'hatyai_roads.geojson')
    edges_clean.to_file(edges_path, driver='GeoJSON')
    print(f"  ✅ Saved: {edges_path}")
    print(f"  Road count: {len(edges_clean)}")

except Exception as e:
    print(f"  ❌ Error: {e}")
    raise

# ── 2. Download points of interest ─────────────────────────────
print("\n[2/4] Downloading shelters and key POIs...")
try:
    # Hospitals
    hospitals = ox.features_from_bbox(
        bbox=HATYAI_BBOX,
        tags={'amenity': 'hospital'}
    )
    hospitals['poi_type'] = 'hospital'

    # Schools (used as emergency shelters in Thailand)
    schools = ox.features_from_bbox(
        bbox=HATYAI_BBOX,
        tags={'amenity': 'school'}
    )
    schools['poi_type'] = 'shelter_school'

    # Temples (used as community shelters)
    temples = ox.features_from_bbox(
        bbox=HATYAI_BBOX,
        tags={'amenity': 'place_of_worship'}
    )
    temples['poi_type'] = 'shelter_temple'

    # Health clinics / pharmacies
    clinics = ox.features_from_bbox(
        bbox=HATYAI_BBOX,
        tags={'amenity': ['clinic', 'pharmacy', 'health_post']}
    )
    clinics['poi_type'] = 'clinic'

    import pandas as pd
    all_pois = pd.concat([hospitals, schools, temples, clinics], ignore_index=True)

    # Keep only point geometries for simplicity
    pois_points = all_pois[all_pois.geometry.geom_type == 'Point'].copy()
    pois_path = os.path.join(OUTPUT_DIR, 'hatyai_pois.geojson')
    pois_points[['geometry', 'poi_type', 'name']].to_file(pois_path, driver='GeoJSON')
    print(f"  ✅ Saved: {pois_path}")
    print(f"  POI counts: hospitals={len(hospitals)}, schools={len(schools)}, "
          f"temples={len(temples)}, clinics={len(clinics)}")

except Exception as e:
    print(f"  ⚠️  POI download partial: {e}")

# ── 3. Download flood-relevant infrastructure ───────────────────
print("\n[3/4] Downloading flood-relevant infrastructure...")
try:
    # Waterways (rivers, canals — flood risk indicators)
    waterways = ox.features_from_bbox(
        bbox=HATYAI_BBOX,
        tags={'waterway': ['river', 'canal', 'stream']}
    )
    waterways_path = os.path.join(OUTPUT_DIR, 'hatyai_waterways.geojson')
    waterways[['geometry', 'name', 'waterway']].to_file(waterways_path, driver='GeoJSON')
    print(f"  ✅ Saved: {waterways_path}")
    print(f"  Waterway count: {len(waterways)}")

except Exception as e:
    print(f"  ⚠️  Waterway download partial: {e}")

# ── 4. Summary ──────────────────────────────────────────────────
print("\n[4/4] Summary")
print(f"  Output directory: {os.path.abspath(OUTPUT_DIR)}")
print("\nFiles created:")
for f in os.listdir(OUTPUT_DIR):
    fpath = os.path.join(OUTPUT_DIR, f)
    size_kb = os.path.getsize(fpath) / 1024
    print(f"  {f} ({size_kb:.1f} KB)")

print("\n✅ Step 1 complete — OSM data ready")
print("   Next: Run 02_simulate_terrain.py")
