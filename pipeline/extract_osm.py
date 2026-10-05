#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OSM (Geofabrik PBF) → нормализованные слои в data/build/osm/.

Слой OSM хранится отдельно от остальных источников (ODbL, решение этапа 0 п.5).
Выход (GeoParquet, EPSG:4326):
  osm_poi.parquet       — объекты (amenity/shop/office/tourism/healthcare/leisure/…)
  osm_highways.parquet  — дороги и улицы (центроид, длина, название)
  osm_addr.parquet      — объекты с addr:* (для замеров номеров домов и индексов)
  osm_bus_routes.parquet— автобусные relations (центроид по членам-путям)
У каждой записи: source, license, source_date, fetched_at.
"""
import math, os, sys, glob, json
import osmium
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POI_KEYS = ["amenity", "shop", "office", "tourism", "healthcare", "leisure", "craft", "emergency", "public_transport", "railway", "aeroway", "historic", "government"]
KEEP = ["name", "name:es", "name:gn", "alt_name", "brand", "operator", "addr:street", "addr:housenumber",
        "addr:city", "addr:postcode", "phone", "website", "opening_hours", "isced:level", "school", "religion",
        "public_transport", "bus", "highway", "building"]

def hav(a, b):
    lon1, lat1, lon2, lat2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    d = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(d))

class H(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.poi, self.hw, self.addr, self.bus = [], [], [], []
        self.way_centroid = {}

    def _poi(self, kind, oid, tags, lon, lat):
        main = next(((k, tags[k]) for k in POI_KEYS if k in tags), None)
        if main is None and not (tags.get("highway") == "bus_stop"):
            return
        if main is None:
            main = ("highway", "bus_stop")
        rec = {"osm_type": kind, "osm_id": oid, "key": main[0], "value": main[1], "lon": lon, "lat": lat}
        for k in KEEP:
            rec[k.replace(":", "_")] = tags.get(k)
        self.poi.append(rec)

    def _addr(self, kind, oid, tags, lon, lat):
        if any(k.startswith("addr:") for k in tags.keys()):
            self.addr.append({"osm_type": kind, "osm_id": oid, "lon": lon, "lat": lat,
                              "housenumber": tags.get("addr:housenumber"), "street": tags.get("addr:street"),
                              "postcode": tags.get("addr:postcode"), "city": tags.get("addr:city"),
                              "src_tag": tags.get("source"), "src_addr_tag": tags.get("source:addr"), "note": tags.get("note"),
                              "is_building": "building" in tags, "is_poi": any(k in tags for k in POI_KEYS)})

    def node(self, n):
        if not n.tags:
            return
        t = {k: v for k, v in n.tags}
        lon, lat = n.location.lon, n.location.lat
        self._poi("n", n.id, t, lon, lat)
        self._addr("n", n.id, t, lon, lat)

    def way(self, w):
        try:
            pts = [(nd.lon, nd.lat) for nd in w.nodes if nd.location.valid()]
        except Exception:
            return
        if not pts:
            return
        t = {k: v for k, v in w.tags}
        cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
        if "highway" in t:
            length = sum(hav(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
            self.hw.append({"osm_id": w.id, "highway": t["highway"], "name": t.get("name"), "ref": t.get("ref"),
                            "surface": t.get("surface"), "length_m": round(length, 1), "lon": cx, "lat": cy})
            self.way_centroid[w.id] = (cx, cy)
        self._poi("w", w.id, t, cx, cy)
        self._addr("w", w.id, t, cx, cy)

    def relation(self, r):
        t = {k: v for k, v in r.tags}
        if t.get("type") == "route" and t.get("route") == "bus":
            ways = [m.ref for m in r.members if m.type == "w"]
            cs = [self.way_centroid[i] for i in ways if i in self.way_centroid]
            cx = sum(c[0] for c in cs) / len(cs) if cs else None
            cy = sum(c[1] for c in cs) / len(cs) if cs else None
            self.bus.append({"osm_id": r.id, "name": t.get("name"), "ref": t.get("ref"), "network": t.get("network"),
                             "operator": t.get("operator"), "from": t.get("from"), "to": t.get("to"),
                             "members_ways": len(ways), "members_located": len(cs), "lon": cx, "lat": cy})

def to_gdf(rows, meta):
    df = pd.DataFrame(rows)
    for k, v in meta.items():
        df[k] = v
    if df.empty:
        return gpd.GeoDataFrame(df)
    ok = df["lon"].notna()
    g = gpd.GeoDataFrame(df[ok].copy(), geometry=[Point(xy) for xy in zip(df.loc[ok, "lon"], df.loc[ok, "lat"])], crs="EPSG:4326")
    return g

def main():
    pbfs = sorted(glob.glob(os.path.join(ROOT, "data", "raw", "osm", "*", "*.osm.pbf")))
    if not pbfs:
        sys.exit("Нет выгрузки OSM в data/raw/osm/<дата>/")
    pbf = pbfs[-1]
    fetched = os.path.basename(os.path.dirname(pbf))
    man = os.path.join(os.path.dirname(pbf), "manifest.json")
    source_date = json.load(open(man))["source_date"] if os.path.exists(man) else None
    h = H()
    h.apply_file(pbf, locations=True, idx="flex_mem")
    meta = {"source": "OpenStreetMap (Geofabrik)", "license": "ODbL-1.0", "source_date": source_date, "fetched_at": fetched}
    out = os.path.join(ROOT, "data", "build", "osm")
    os.makedirs(out, exist_ok=True)
    for name, rows in [("osm_poi", h.poi), ("osm_highways", h.hw), ("osm_addr", h.addr), ("osm_bus_routes", h.bus)]:
        g = to_gdf(rows, meta)
        g.to_parquet(os.path.join(out, name + ".parquet"))
        print(f"{name}: {len(g)}")

if __name__ == "__main__":
    main()
