#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Клиентские поисковые индексы карты → site/search/ (этап 3).

Файлы разделены по источникам (решение этапа 0 п.5, ODbL): объединение — в браузере.
  territorios.json       INE: департаменты, дистрикты, барио (название, тип, родитель, путь страницы, центр, bbox)
  calles_ine.json        INE «Vías»: улицы с названием по дистриктам (центр, bbox)
  calles_osm.json        OSM: улицы с названием по дистриктам (центр, bbox)
  cruces/<дистрикт>.json INE: перекрёстки улиц с названием («calle X y calle Y»), по дистриктам
  obj_ine.json / obj_osm.json / obj_ov.json  объекты по источникам (poi_common.py)
Формат — массивы массивов (компактно); схема полей — в "fields" каждого файла.
"""
import gzip, json, os, re, sys
from collections import defaultdict
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely import STRtree
from shapely.ops import unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
B = lambda *p: os.path.join(ROOT, "data", "build", *p)
OUT = os.path.join(ROOT, "site", "search")
UTM = "EPSG:32721"

def dump(name, fields, rows, meta=None):
    path = os.path.join(OUT, name); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"fields": fields, "meta": meta or {}, "rows": rows}, f, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return os.path.getsize(path)

r5 = lambda v: round(float(v), 5)

def territorios():
    d = json.load(gzip.open(os.path.join(ROOT, "site", "build-scripts", "data", "territorios.json.gz"), "rt", encoding="utf-8"))
    recs = d["territorios"]
    t = gpd.read_parquet(B("ine", "territorios.parquet"), columns=["code", "geometry"]).set_index("code")
    rows = []
    for code, r in recs.items():
        if code == "00":
            continue
        if r["level"] == "departamento": k = "dep"
        elif r["level"] == "distrito": k = "cap" if r["dpto"] == "00" else "dis"
        else:
            k = "ind" if r["name"].lower().startswith("comunidad indígena") else ("bar" if r.get("urban") else "loc")
        parent = ""
        if r["level"] == "distrito" and r["dpto"] != "00":
            parent = recs[r["dpto"]]["name"]
        elif r["level"] == "barrio_localidad":
            dis = recs[r["parent"]]
            parent = dis["name"] + ("" if r["dpto"] == "00" else ", " + recs[r["dpto"]]["name"])
        b = t.loc[code].geometry.bounds
        pop = (r.get("census") or {}).get("pob1")
        rows.append([r["name"], k, parent, "/".join(r["path"]) + "/", r5(r["lon"]), r5(r["lat"]), [r5(x) for x in b], code, r.get("name_ru") or "", pop or 0])
    return dump("territorios.json", ["name", "kind", "parent", "path", "lon", "lat", "bbox", "code", "name_ru", "pop"], rows,
                {"source": "INE Paraguay", "license": "Decreto 4064/2015"}), recs

def norm_name(s):
    return re.sub(r"\s+", " ", str(s)).strip()

def title_es(s):
    from prepare_site_territorios import title_es as te
    return te(s)

def streets(recs):
    dis = gpd.read_parquet(B("ine", "territorios.parquet"))
    dis = dis[dis.level == "distrito"][["code", "geometry"]]
    dname = {c: recs[c]["name"] for c in dis.code}
    def group(g, name_col):
        g = g[g[name_col].notna() & (g[name_col].astype(str).str.strip() != "")].copy()
        g["nm"] = g[name_col].map(norm_name)
        pts = g.copy(); pts["geometry"] = g.geometry.representative_point()
        j = gpd.sjoin(pts[["nm", "geometry"]], dis, predicate="within")
        g = g.loc[j.index.unique()]; g["dcode"] = j[~j.index.duplicated()]["code"]
        return g
    v = gpd.read_parquet(B("ine", "ine_vias.parquet"), columns=["name", "urban", "geometry"])
    v = group(v[v.urban], "name")
    rows, by_dis = [], {}
    for (dc, nm), gg in v.groupby(["dcode", "nm"]):
        b = gg.total_bounds; c = gg.geometry.iloc[len(gg) // 2].interpolate(0.5, normalized=True)
        rows.append([title_es(nm), dc, dname.get(dc, ""), r5(c.x), r5(c.y), [r5(x) for x in b]])
    s1 = dump("calles_ine.json", ["name", "dcode", "district", "lon", "lat", "bbox"], rows,
              {"source": "INE Paraguay — Vías Paraguay 2022", "license": "Decreto 4064/2015"})
    # перекрёстки (INE): пересечения улиц с разными названиями внутри дистрикта
    n_cross = 0; tot = 0
    vu = v.to_crs(UTM)
    for dc, gd in vu.groupby("dcode"):
        geoms, names = [], []
        for nm, gg in gd.groupby("nm"):
            geoms.append(unary_union(gg.geometry.values)); names.append(nm)
        tree = STRtree(geoms); out = {}
        for i, g in enumerate(geoms):
            for jdx in tree.query(g, predicate="intersects"):
                if jdx <= i:
                    continue
                inter = g.intersection(geoms[jdx])
                if inter.is_empty:
                    continue
                p = inter.representative_point() if inter.geom_type != "Point" else inter
                out[(names[i], names[jdx])] = p
        if not out:
            continue
        pts = gpd.GeoSeries(list(out.values()), crs=UTM).to_crs(4326)
        crows = [[title_es(a), title_es(b), r5(p.x), r5(p.y)] for (a, b), p in zip(out.keys(), pts)]
        tot += dump(f"cruces/{dc}.json", ["a", "b", "lon", "lat"], crows, {"source": "INE Paraguay — Vías Paraguay 2022 (intersecciones calculadas)"})
        n_cross += len(crows)
    # OSM — отдельный файл
    o = gpd.read_parquet(B("osm", "osm_highways.parquet"), columns=["highway", "name", "geometry"])
    o = o[o.highway.isin(["residential", "living_street", "tertiary", "secondary", "primary", "unclassified", "trunk", "pedestrian"])]
    o = group(o, "name")
    orows = []
    for (dc, nm), gg in o.groupby(["dcode", "nm"]):
        b = gg.total_bounds; c = gg.geometry.iloc[len(gg) // 2]
        orows.append([nm, dc, dname.get(dc, ""), r5(c.x), r5(c.y), [r5(x) for x in b]])
    s2 = dump("calles_osm.json", ["name", "dcode", "district", "lon", "lat", "bbox"], orows,
              {"source": "© OpenStreetMap contributors", "license": "ODbL-1.0"})
    print(f"calles_ine {len(rows)} ({s1//1024} KB), calles_osm {len(orows)} ({s2//1024} KB), cruces {n_cross} ({tot//1024} KB)")

def objects():
    import poi_common as pc
    meta = {"poi_ine": ("obj_ine.json", "INE Paraguay", "Decreto 4064/2015"),
            "poi_osm": ("obj_osm.json", "© OpenStreetMap contributors", "ODbL-1.0"),
            "poi_ov": ("obj_ov.json", "Overture Maps Foundation", "CDLA-Permissive-2.0")}
    for k, df in pc.poi_sources().items():
        df = df[df.name.astype(str).str.strip() != ""]
        rows = [[title_es(n) if k == "poi_ine" else n, r, ty, r5(x), r5(y), i] for n, r, ty, x, y, i in
                zip(df.name, df.rubric, df.type, df.lon, df.lat, df.id)]
        f, src, lic = meta[k]
        sz = dump(f, ["name", "rubric", "type", "lon", "lat", "id"], rows, {"source": src, "license": lic})
        print(f, len(rows), sz // 1024, "KB")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    s, recs = territorios(); print("territorios", s // 1024, "KB")
    streets(recs)
    objects()
