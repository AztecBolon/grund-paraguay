#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Автобусные линии OSM с геометрией (этап 5) → data/build/osm/osm_bus_lines.parquet

route=bus: номер (ref), название, перевозчик, линия маршрута (MultiLineString из путей-участников)
и id остановок-участников (роли stop / platform). Нужны, чтобы на странице объекта в зоне A
показать, какие линии проходят у ближайших остановок. OSM — ODbL; маршруты Gran Asunción
меняются реформой 2026–2028, поэтому на страницах указывается дата выгрузки.
"""
import glob, os
import osmium
import geopandas as gpd
from shapely.geometry import LineString, MultiLineString

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "build", "osm", "osm_bus_lines.parquet")

class Rels(osmium.SimpleHandler):
    def __init__(self):
        super().__init__(); self.rels = {}
    def relation(self, r):
        if r.tags.get("type") == "route" and r.tags.get("route") in ("bus", "trolleybus", "minibus"):
            self.rels[r.id] = {"ref": r.tags.get("ref"), "name": r.tags.get("name"), "operator": r.tags.get("operator"),
                               "ways": [m.ref for m in r.members if m.type == "w"],
                               "stops": [m.ref for m in r.members if m.type == "n" and (m.role.startswith("stop") or m.role.startswith("platform"))]}

class Ways(osmium.SimpleHandler):
    def __init__(self, need):
        super().__init__(); self.need = need; self.geom = {}
    def way(self, w):
        if w.id in self.need:
            try:
                self.geom[w.id] = LineString([(n.lon, n.lat) for n in w.nodes])
            except osmium.InvalidLocationError:
                pass

def main():
    pbf = sorted(glob.glob(os.path.join(ROOT, "data", "raw", "osm", "*", "*.osm.pbf")))[-1]
    r = Rels(); r.apply_file(pbf)
    need = {w for v in r.rels.values() for w in v["ways"]}
    w = Ways(need); w.apply_file(pbf, locations=True)
    rows = []
    for rid, v in r.rels.items():
        parts = [w.geom[x] for x in v["ways"] if x in w.geom and len(w.geom[x].coords) > 1]
        if not parts:
            continue
        rows.append({"osm_id": rid, "ref": v["ref"], "name": v["name"], "operator": v["operator"],
                     "stops": ",".join(map(str, v["stops"])), "geometry": MultiLineString(parts)})
    g = gpd.GeoDataFrame(rows, geometry="geometry", crs=4326)
    g["source"] = "OpenStreetMap (Geofabrik)"; g["license"] = "ODbL-1.0"
    g.to_parquet(OUT)
    print(len(g), "линий →", OUT)

if __name__ == "__main__":
    main()
