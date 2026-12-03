#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Здания Google Open Buildings v3 для Энкарнасьона и Большого Асунсьона — там, где их нет в OSM.

Источник: слой INE «OPEN_BUILDINGS_PY_1» (перепубликация Google Open Buildings; geonode.ine.gov.py, WFS,
выгрузка 13.10.2026 кусками по bbox, SHAPE-ZIP, EPSG:32721). Google Open Buildings — CC BY 4.0 или ODbL
на выбор; в метаданных INE — public_domain. Слой в тайлах отдельный от OSM (решение этапа 0, п. 5).

  python3 pipeline/ob_buildings.py   →  data/build/tiles/l_buildings_ob.geojsonseq  (+ отчёт в stdout)

Правила:
- дубли на стыках кусков — по полю id (plus code Google);
- порог уверенности модели confidence ≥ 0,70 (ниже — много ложных контуров на крышах навесов и пятнах);
- контур не берём, если он пересекается с любым зданием OSM (OSM приоритетнее).
"""
import glob, json, os, sys
import geopandas as gpd, pandas as pd
from shapely.geometry import shape
from shapely.strtree import STRtree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = sorted(glob.glob(os.path.join(ROOT, "data", "raw", "open-buildings", "*")))[-1]
W = os.path.join(ROOT, "data", "build", "tiles")
CONF = 0.70

def main():
    parts = []
    for z in sorted(glob.glob(os.path.join(RAW, "*.zip"))):
        g = gpd.read_file(f"zip://{z}")
        g = g.set_crs(32721, allow_override=True) if g.crs is None else g
        parts.append(g.to_crs(4326)[["id", "confidence", "area_in_me", "geometry"]])
        print(os.path.basename(z), len(g))
    ob = pd.concat(parts, ignore_index=True)
    n0 = len(ob)
    ob = ob.drop_duplicates("id")
    n1 = len(ob)
    ob = ob[ob.confidence >= CONF].reset_index(drop=True)
    n2 = len(ob)
    x0, y0, x1, y1 = ob.total_bounds
    osm = []
    with open(os.path.join(W, "l_buildings.geojsonseq"), encoding="utf-8") as f:
        for line in f:
            ft = json.loads(line.lstrip("\x1e"))
            c = ft["geometry"]["coordinates"][0]
            while isinstance(c[0][0], list):
                c = c[0]
            x, y = c[0][:2]
            if x0 - .01 <= x <= x1 + .01 and y0 - .01 <= y <= y1 + .01:
                osm.append(shape(ft["geometry"]))
    tree = STRtree(osm)
    hit = set(tree.query(ob.geometry.values, predicate="intersects")[0])
    keep = ob[~ob.index.isin(hit)]
    with open(os.path.join(W, "l_buildings_ob.geojsonseq"), "w", encoding="utf-8") as f:
        for g, c in zip(keep.geometry, keep.confidence):
            f.write(json.dumps({"type": "Feature", "geometry": g.__geo_interface__, "properties": {"mz": 14}}) + "\n")
    rep = {"raw": n0, "unique": n1, "conf>=0.70": n2, "osm_buildings_in_bbox": len(osm), "overlap_osm": len(hit), "kept": len(keep)}
    json.dump(rep, open(os.path.join(W, "ob_report.json"), "w"), indent=1)
    print(rep)

if __name__ == "__main__":
    main()
