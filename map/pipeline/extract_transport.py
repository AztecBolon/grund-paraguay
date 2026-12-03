#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Транспорт из OSM: аэродромы, пограничный контроль, паромные переправы, автовокзалы, ЖД-станции.

Источник — последняя выгрузка data/raw/osm/<дата>/*.osm.pbf (ODbL). Нужен только pyosmium (pip install osmium),
без osmium-tool и geopandas — работает и на Windows.

  python3 pipeline/extract_transport.py  →  data/build/transport/osm_transport.json  (+ сводка в stdout)

Что берём (точка: узел — как есть; линия/контур — среднее его узлов; мультиполигон — центр рамки):
  aeroway=aerodrome                                     → aeropuerto (с iata, icao, aerodrome:type, operator)
  barrier=border_control, amenity=customs               → frontera
  amenity=ferry_terminal                                → balsa
  amenity=bus_station, public_transport=station + bus   → terminal
  railway=station|halt, public_transport=station + train → tren
  route=ferry (линии переправ)                          → balsa_line (концы линии — для сопредельного берега)
  place=city|town|village|hamlet|suburb (узлы)          → places (приблизительная точка поста DNM, если своей нет)
Классы и подписи решаются в prepare_site_transporte.py вместе с ручной курацией data/curation/transporte.json.
"""
import glob, json, os, sys
import osmium

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "build", "transport")
KEEP = ["name", "name:es", "name:ru", "official_name", "alt_name", "iata", "icao", "aerodrome:type", "aerodrome", "operator",
        "railway", "public_transport", "bus", "train", "amenity", "barrier", "aeroway", "website", "phone", "opening_hours",
        "addr:street", "addr:city", "wikidata", "disused", "usage", "service", "route", "ref", "status"]

PLACES = {"city", "town", "village", "hamlet", "suburb"}   # населённые пункты — для приблизительной точки поста DNM без своей точки в OSM

def kind(t):
    if t.get("aeroway") == "aerodrome": return "aeropuerto"
    if t.get("barrier") == "border_control" or t.get("amenity") == "customs": return "frontera"
    if t.get("amenity") == "ferry_terminal": return "balsa"
    if t.get("amenity") == "bus_station" or (t.get("public_transport") == "station" and t.get("bus") == "yes"): return "terminal"
    if t.get("railway") in ("station", "halt") or (t.get("public_transport") == "station" and t.get("train") == "yes"): return "tren"
    return None

class H(osmium.SimpleHandler):
    def __init__(self):
        super().__init__(); self.rows = []; self.ferry = []; self.places = []; self.rel_ways = {}; self.way_pts = {}
    def _put(self, typ, oid, t, lon, lat):
        k = kind(t)
        if k:
            self.rows.append({"id": f"osm:{typ}{oid}", "kind": k, "lon": round(lon, 6), "lat": round(lat, 6),
                              "tags": {x: t[x] for x in KEEP if x in t}})
    def node(self, n):
        t = dict(n.tags)
        if t and n.location.valid():
            self._put("n", n.id, t, n.location.lon, n.location.lat)
            if t.get("place") in PLACES and t.get("name"):
                self.places.append({"id": f"osm:n{n.id}", "name": t["name"], "place": t["place"],
                                    "lon": round(n.location.lon, 6), "lat": round(n.location.lat, 6)})
    def way(self, w):
        t = dict(w.tags)
        pts = [(nd.lon, nd.lat) for nd in w.nodes if nd.location.valid()]
        if not pts:
            return
        if w.id in self.rel_ways:
            self.way_pts[w.id] = pts
        if t.get("route") == "ferry":
            self.ferry.append({"id": f"osm:w{w.id}", "a": [round(c, 6) for c in pts[0]], "b": [round(c, 6) for c in pts[-1]],
                               "tags": {x: t[x] for x in KEEP if x in t}})
            return
        if t:
            self._put("w", w.id, t, sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))

class R(osmium.SimpleHandler):
    """Первый проход: отношения-объекты (мультиполигоны аэропортов и т.п.) — запоминаем их пути."""
    def __init__(self):
        super().__init__(); self.rels = []
    def relation(self, r):
        t = dict(r.tags)
        if kind(t):
            self.rels.append((r.id, t, [m.ref for m in r.members if m.type == "w"]))

def main():
    pbf = sorted(glob.glob(os.path.join(ROOT, "data", "raw", "osm", "*", "*.osm.pbf")))[-1]
    print("pbf:", os.path.relpath(pbf, ROOT))
    r = R(); r.apply_file(pbf)
    h = H(); h.rel_ways = {w for _, _, ws in r.rels for w in ws}
    h.apply_file(pbf, locations=True)
    for rid, t, ws in r.rels:
        pts = [p for w in ws for p in h.way_pts.get(w, [])]
        if pts:
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            h._put("r", rid, t, (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
    os.makedirs(OUT, exist_ok=True)
    date = os.path.basename(os.path.dirname(pbf))
    json.dump({"source": "© OpenStreetMap contributors", "license": "ODbL-1.0", "pbf": os.path.basename(pbf), "date": date,
               "objects": h.rows, "ferry_lines": h.ferry, "places": h.places},
              open(os.path.join(OUT, "osm_transport.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    from collections import Counter
    print("objects:", dict(Counter(x["kind"] for x in h.rows)), "ferry lines:", len(h.ferry))

if __name__ == "__main__":
    main()
