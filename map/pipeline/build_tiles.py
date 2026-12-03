#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Векторные тайлы карты → site/tiles/paraguay.pmtiles (этап 3).

Источники и слои (тайлы — «произведённая работа» по ODbL; источник каждого слоя — в его имени/свойствах):
  OSM (ODbL):      roads, waterway, water, landuse, buildings, places, rail
  INE (Decreto 4064/2015): terr (полигоны департаментов/дистриктов/барио с кодом), terr_label (точки подписей),
                   admin (их границы линиями)
  объекты:         poi_ine, poi_osm, poi_ov — отдельные слои по источникам (Overture: CDLA-Permissive-2.0)
Требует: osmium-tool, tippecanoe ≥ 2.17 (вывод .pmtiles). На Windows — запуск через WSL или Docker.
"""
import json, os, subprocess, sys, glob
import geopandas as gpd
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = lambda *p: os.path.join(ROOT, "data", "build", *p)
W = B("tiles"); os.makedirs(W, exist_ok=True)
OUT = os.path.join(ROOT, "site", "tiles"); os.makedirs(OUT, exist_ok=True)

ROAD = {"motorway": "motorway", "motorway_link": "motorway", "trunk": "trunk", "trunk_link": "trunk",
        "primary": "primary", "primary_link": "primary", "secondary": "secondary", "secondary_link": "secondary",
        "tertiary": "tertiary", "tertiary_link": "tertiary", "residential": "minor", "unclassified": "minor",
        "living_street": "minor", "road": "minor", "service": "service", "track": "track",
        "pedestrian": "path", "footway": "path", "path": "path", "cycleway": "path", "steps": "path", "bridleway": "path"}
ROAD_MINZ = {"motorway": 4, "trunk": 5, "primary": 7, "secondary": 9, "tertiary": 10, "minor": 12, "service": 14, "track": 12, "path": 14}
LANDUSE = [
    (("leisure", {"park", "garden", "nature_reserve"}), "park"), (("boundary", {"protected_area", "national_park"}), "park"),
    (("natural", {"wood"}), "wood"), (("landuse", {"forest"}), "wood"), (("natural", {"wetland"}), "wetland"),
    (("landuse", {"residential"}), "residential"), (("landuse", {"industrial", "commercial", "retail", "military"}), "industrial"),
    (("landuse", {"farmland", "meadow", "grass"}), "grass"), (("natural", {"grassland", "scrub", "sand"}), "grass"),
    (("landuse", {"cemetery"}), "cemetery"), (("leisure", {"pitch", "stadium", "golf_course"}), "pitch"),
    (("amenity", {"hospital", "school", "university"}), "institution"), (("aeroway", {"aerodrome"}), "airport"),
]
PLACE_MINZ = {"city": 5, "town": 8, "village": 11, "suburb": 12, "neighbourhood": 14, "hamlet": 13, "locality": 14, "isolated_dwelling": 14}

def run(cmd):
    print("$", " ".join(cmd)); subprocess.run(cmd, check=True)

def osm_layers():
    pbfs = sorted(glob.glob(os.path.join(ROOT, "data", "raw", "osm", "*", "*.osm.pbf")))
    pbf = pbfs[-1]
    flt, seq = os.path.join(W, "filtered.osm.pbf"), os.path.join(W, "all.geojsonseq")
    run(["osmium", "tags-filter", pbf, "w/highway", "nwr/natural=water,wood,wetland,scrub,grassland,sand",
         "nwr/waterway=riverbank,river,stream,canal,dock", "nwr/landuse", "nwr/leisure=park,pitch,stadium,golf_course,nature_reserve,garden",
         "nwr/amenity=university,hospital,school", "n/place", "nwr/aeroway=aerodrome,runway", "w/railway=rail", "nwr/building",
         "nwr/boundary=protected_area,national_park", "-o", flt, "--overwrite"])
    cfg = os.path.join(W, "export.json")
    json.dump({"attributes": {k: False for k in ["type", "id", "version", "changeset", "timestamp", "uid", "user", "way_nodes"]},
               "linear_tags": True, "area_tags": True,
               "include_tags": ["highway", "name", "ref", "natural", "waterway", "landuse", "leisure", "place", "population",
                                "aeroway", "railway", "building", "boundary", "amenity", "intermittent", "tunnel", "bridge"]}, open(cfg, "w"))
    run(["osmium", "export", flt, "-c", cfg, "-f", "geojsonseq", "-o", seq, "--overwrite"])
    outs = {k: open(os.path.join(W, f"l_{k}.geojsonseq"), "w", encoding="utf-8") for k in
            ["roads", "waterway", "water", "landuse", "buildings", "places", "rail"]}
    n = {k: 0 for k in outs}
    def put(layer, geom, props, minz):
        outs[layer].write(json.dumps({"type": "Feature", "geometry": geom, "properties": {**props, "mz": minz}},
                                     ensure_ascii=False) + "\n"); n[layer] += 1
    with open(seq, encoding="utf-8") as f:
        for line in f:
            line = line.lstrip("\x1e")
            if not line.strip():
                continue
            ft = json.loads(line); p = ft.get("properties") or {}; g = ft["geometry"]; gt = g["type"]
            line_g = gt in ("LineString", "MultiLineString"); poly_g = gt in ("Polygon", "MultiPolygon")
            if "highway" in p and line_g:
                c = ROAD.get(p["highway"])
                if c:
                    pr = {"class": c}
                    if p.get("name"): pr["name"] = p["name"]
                    if p.get("ref"): pr["ref"] = p["ref"]
                    if p.get("bridge"): pr["bridge"] = 1
                    if p.get("tunnel"): pr["tunnel"] = 1
                    put("roads", g, pr, ROAD_MINZ[c])
                continue
            if p.get("building") and poly_g:
                put("buildings", g, {}, 13); continue
            if p.get("place") and gt == "Point":
                c = p["place"]
                if c in PLACE_MINZ and p.get("name"):
                    pr = {"class": c, "name": p["name"]}
                    try: pr["pop"] = int(str(p.get("population", "")).replace(".", "").replace(",", ""))
                    except ValueError: pass
                    put("places", g, pr, PLACE_MINZ[c])
                continue
            if p.get("waterway") in ("river", "stream", "canal") and line_g:
                c = p["waterway"]; pr = {"class": c}
                if p.get("name"): pr["name"] = p["name"]
                put("waterway", g, pr, 6 if c == "river" else 11); continue
            if poly_g and (p.get("natural") == "water" or p.get("waterway") in ("riverbank", "dock") or p.get("landuse") == "reservoir"):
                put("water", g, {"name": p["name"]} if p.get("name") else {}, 4); continue
            if p.get("railway") == "rail" and line_g:
                put("rail", g, {}, 9); continue
            if p.get("aeroway") == "runway" and line_g:
                put("rail", g, {"class": "runway"}, 10); continue
            if poly_g:
                for (k, vals), c in LANDUSE:
                    if p.get(k) in vals:
                        put("landuse", g, {"class": c}, 6 if c in ("park", "wood", "wetland") else 10); break
    for f in outs.values():
        f.close()
    print("osm layers:", n)

def ine_layers():
    t = gpd.read_parquet(B("ine", "territorios.parquet"))
    rows = []
    for lvl, minz, maxz in [("departamento", 3, 14), ("distrito", 7, 14), ("barrio_localidad", 11, 14)]:
        s = t[t.level == lvl]
        for code, name, g in zip(s.code, s.name, s.geometry):
            rows.append((lvl, code, name, g, minz))
    with open(os.path.join(W, "l_terr.geojsonseq"), "w", encoding="utf-8") as fp, open(os.path.join(W, "l_admin.geojsonseq"), "w", encoding="utf-8") as fl:
        for lvl, code, name, g, minz in rows:
            props = {"level": lvl, "code": code, "name": name, "mz": minz}
            fp.write(json.dumps({"type": "Feature", "geometry": g.__geo_interface__, "properties": props}, ensure_ascii=False) + "\n")
            fl.write(json.dumps({"type": "Feature", "geometry": g.boundary.__geo_interface__, "properties": {"level": lvl, "mz": minz}}) + "\n")
    # подписи территорий — одна точка на полигон (иначе подпись полигона повторяется в каждом тайле)
    with open(os.path.join(W, "l_terr_label.geojsonseq"), "w", encoding="utf-8") as fp:
        for lvl, code, name, g, minz in rows:
            if lvl == "barrio_localidad":
                continue
            p = g.representative_point()
            fp.write(json.dumps({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(p.x, 5), round(p.y, 5)]},
                                 "properties": {"level": lvl, "code": code, "name": name, "mz": minz}}, ensure_ascii=False) + "\n")
    print("ine terr:", len(rows))

def poi_layers():
    import poi_common as pc
    for name, gdf in pc.poi_sources().items():
        with open(os.path.join(W, f"l_{name}.geojsonseq"), "w", encoding="utf-8") as f:
            for r in gdf.itertuples():
                props = {"id": r.id, "rubric": r.rubric, "name": r.name, "mz": 13 if r.rubric != "other" else 14}
                f.write(json.dumps({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(r.lon, 6), round(r.lat, 6)]},
                                    "properties": props}, ensure_ascii=False) + "\n")
        print(name, len(gdf))

# Минимальный зум объекта — свойство "mz" и фильтр -j по $zoom. Ключ "tippecanoe": {"minzoom"} у объекта
# в tippecanoe 2.49 ломает выборку (в тайле остаётся один объект на слой) — проверено на этапе 3.
ZOOM_FILTER = {"*": ["any"] + [["all", ["==", "mz", z], [">=", "$zoom", z]] for z in range(0, 15)]}

def tiles():
    out = os.path.join(OUT, "paraguay.pmtiles")
    layers = ["roads", "waterway", "water", "landuse", "buildings", "places", "rail", "terr", "terr_label", "admin", "poi_ine", "poi_osm", "poi_ov"]
    cmd = ["tippecanoe", "-o", out, "--force", "-Z3", "-z14", "-r1", "--simplification=4", "--detect-shared-borders",
           "--drop-densest-as-needed", "--extend-zooms-if-still-dropping", "--no-tile-size-limit" if False else "--maximum-tile-bytes=1500000",
           "--attribution=© OpenStreetMap contributors; INE Paraguay; Overture Maps Foundation", "--name=Paraguay Map", "-q",
           "-j", json.dumps(ZOOM_FILTER)]
    if os.path.exists(os.path.join(W, "l_buildings_ob.geojsonseq")):   # здания Google Open Buildings — отдельным слоем
        layers.insert(layers.index("buildings") + 1, "buildings_ob")
        cmd[cmd.index("--attribution=© OpenStreetMap contributors; INE Paraguay; Overture Maps Foundation")] = \
            "--attribution=© OpenStreetMap contributors; INE Paraguay; Overture Maps Foundation; Google Open Buildings"
    for l in layers:
        cmd += ["-L", f"{l}:{os.path.join(W, 'l_' + l + '.geojsonseq')}"]
    run(cmd)
    print("pmtiles:", round(os.path.getsize(out) / 1e6, 1), "MB")

if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    steps = sys.argv[1:] or ["osm", "ine", "poi", "tiles"]
    if "osm" in steps: osm_layers()
    if "ine" in steps: ine_layers()
    if "poi" in steps: poi_layers()
    if "tiles" in steps: tiles()
