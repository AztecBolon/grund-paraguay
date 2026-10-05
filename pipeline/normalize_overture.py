#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Overture Places (data/raw/overture-places/<дата>/places_py.parquet) → data/build/overture/overture_places.parquet.
Пропускается, если выгрузки ещё нет (её делает fetch_overture.py на компьютере заказчика)."""
import glob, os, json, sys
import duckdb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def main():
    files = sorted(glob.glob(os.path.join(ROOT, "data", "raw", "overture-places", "*", "places_py.parquet")))
    if not files:
        print("overture: выгрузки нет — шаг пропущен (запустите pipeline/fetch_overture.py на компьютере)")
        return
    src = files[-1]; d = os.path.dirname(src)
    man = json.load(open(os.path.join(d, "manifest.json"))) if os.path.exists(os.path.join(d, "manifest.json")) else {}
    out = os.path.join(ROOT, "data", "build", "overture"); os.makedirs(out, exist_ok=True)
    con = duckdb.connect(); con.execute("INSTALL spatial; LOAD spatial;")
    cols = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{src}')").fetchall()]
    cat = "categories.primary" if "categories" in cols else ("basic_category" if "basic_category" in cols else "NULL")
    con.execute(f"""
      COPY (SELECT id AS overture_id, names.primary AS name, {cat} AS category, confidence,
                   ST_X(geometry) AS lon, ST_Y(geometry) AS lat,
                   'Overture Maps — Places {man.get("release","")}' AS source, 'CDLA-Permissive-2.0' AS license,
                   '{man.get("release","")}' AS source_date, '{os.path.basename(d)}' AS fetched_at
            FROM read_parquet('{src}')) TO '{out}/overture_places_raw.parquet' (FORMAT PARQUET)""")
    import geopandas as gpd, pandas as pd
    df = pd.read_parquet(f"{out}/overture_places_raw.parquet")
    g = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.lon, df.lat), crs="EPSG:4326")
    g.to_parquet(f"{out}/overture_places.parquet"); os.remove(f"{out}/overture_places_raw.parquet")
    print(f"overture_places: {len(g)}")

if __name__ == "__main__":
    main()
