#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Улицы и объекты города (этап 4, пилот — Encarnación) → site/build-scripts/data/ciudad-<ключ>.json.gz

  python3 pipeline/prepare_site_ciudad.py [encarnacion]

Улицы. Источники — слой улиц INE «Vías 2022» (городские, с названием) и улицы OSM (линии из тайлового слоя).
  Одна улица = одна «сущность»: отрезки с одинаковым нормализованным названием, лежащие рядом.
  Одноимённые улицы в разных частях города — разные сущности («тёзки»).
  INE и OSM сводятся по названию и по геометрии (линии OSM в 15 м от линии INE). Если названия
  у источников разные — сохраняются оба, на странице пометка «источники расходятся».
Объекты. Слои INE / OSM / Overture (poi_common.py), внутри дистрикта, кроме рубрики «other».
  Дубли объединяются: ≤150 м, та же рубрика и похожее название (token_set ≥ 80; для разных рубрик —
  token_sort ≥ 90). Пары ≤50 м с похожестью 60–79 не объединяются и уходят в список ручной проверки.
  Название и точка — OSM → INE → Overture; рубрика — INE → OSM → Overture. Источники перечисляются все.
Для каждого объекта: барио (INE), ближайшая улица и перекрёсток (ориентир «esq.» / «casi»),
  ориентиры рядом, остановки OSM, счётчики инфраструктуры в 500 м, контакты с указанием источника.
"""
import gzip, json, math, os, re, sys, unicodedata
from collections import Counter, defaultdict
import numpy as np
import pandas as pd
import geopandas as gpd
from rapidfuzz import fuzz
from scipy.spatial import cKDTree
from shapely import STRtree
from shapely.geometry import shape, Point, LineString, MultiLineString, box
from shapely.ops import unary_union, linemerge

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import poi_common as pc
from prepare_site_territorios import title_es, slugify, Proj

ROOT = os.path.dirname(HERE)
B = lambda *p: os.path.join(ROOT, "data", "build", *p)
OUT = os.path.join(ROOT, "site", "build-scripts", "data")
UTM = "EPSG:32721"

def load_cities():
    """Пилот этапа 4 — Encarnación; этап 5 — Gran Asunción (зона A): Asunción + 14 дистриктов Central.
    Каждый дистрикт — отдельный «город» со своими улицами и объектами; ключ — slug дистрикта."""
    with gzip.open(os.path.join(OUT, "territorios.json.gz"), "rt", encoding="utf-8") as f:
        recs = json.load(f)["territorios"]
    out = {"encarnacion": {"districts": ["0701"], "name": "Encarnación"}}
    for code, r in recs.items():
        if r["level"] == "distrito" and r["zone"] == "A":
            out[r["path"][-1]] = {"districts": [code], "name": r["name"]}
    return out

CITIES = load_cities()

# ------------------------------------------------------------------ названия
AB = {"avda": "avenida", "av": "avenida", "avd": "avenida", "mcal": "mariscal", "gral": "general", "tte": "teniente",
      "cnel": "coronel", "pdte": "presidente", "pte": "presidente", "dr": "doctor", "dra": "doctora", "sta": "santa",
      "sto": "santo", "ing": "ingeniero", "cap": "capitan", "cptan": "capitan", "sgto": "sargento", "mons": "monsenor",
      "pje": "pasaje", "prof": "profesor", "gob": "gobernador", "cdte": "comandante", "rca": "republica", "nra": "nuestra",
      "sra": "senora", "esc": "escuela", "col": "colegio", "bas": "basica", "nac": "nacional", "pbro": "presbitero",
      "fdo": "fernando", "fco": "francisco", "gdor": "gobernador"}
STOP = {"de", "del", "la", "las", "los", "el", "calle", "y", "e"}
GENERIC = {"avenida"}
ROAD_CODE = re.compile(r"^(?:py|d)\d+$")

def deacc(s):
    s = unicodedata.normalize("NFD", str(s).lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")

def toks(s, drop_generic=True):
    out = []
    for t in re.sub(r"[^a-z0-9]+", " ", deacc(s)).split():
        for x in AB.get(t, t).split():
            if x in STOP or ROAD_CODE.match(x) or (drop_generic and x in GENERIC):
                continue
            out.append(x)
    return out

NONAME = {"sn", "s n", "sin nombre", "innominada", "nn", "s nombre", "calle sin nombre"}

def nkey(s):
    k = " ".join(toks(s))
    return "" if k in NONAME or re.sub(r"[^a-z]", "", deacc(s)) in ("sn", "sinnombre") else k

def clean_ine_street(n):
    """Код дороги в начале названия INE («Py03 - Brasil», «D025 - Avda. España») на странице не нужен."""
    n = re.sub(r"^\s*(?:py|d)\s*\d+\s*-\s*", "", str(n), flags=re.I)
    return title_es(re.sub(r"\s+", " ", n).strip())

def r5(v):
    return round(float(v), 5)

# ------------------------------------------------------------------ геометрия
def split_far(lines, gap=400):
    """Отрезки одного названия → группы, разнесённые больше чем на gap м (тёзки)."""
    if len(lines) == 1:
        return [lines]
    buf = unary_union([l.buffer(gap / 2) for l in lines])
    parts = list(buf.geoms) if buf.geom_type == "MultiPolygon" else [buf]
    if len(parts) == 1:
        return [lines]
    groups = [[] for _ in parts]
    for l in lines:
        c = l.representative_point()
        i = min(range(len(parts)), key=lambda k: parts[k].distance(c))
        groups[i].append(l)
    return [g for g in groups if g]

def as_lines(g):
    if g.is_empty:
        return []
    if g.geom_type == "LineString":
        return [g]
    if g.geom_type == "MultiLineString":
        return list(g.geoms)
    if hasattr(g, "geoms"):
        return [x for p in g.geoms for x in as_lines(p)]
    return []

def to_wgs_coords(geom_utm, tol=2.0):
    g = gpd.GeoSeries([geom_utm.simplify(tol)], crs=UTM).to_crs(4326).iloc[0]
    return [[[r5(x), r5(y)] for x, y in l.coords] for l in as_lines(g)]

def proj_line(pr, lines_wgs):
    parts = []
    for l in lines_wgs:
        pts = [(round((x - pr.x0) * pr.k * pr.s, 1), round((pr.y1 - y) * pr.s, 1)) for x, y in l]
        if len(pts) >= 2:
            parts.append("M" + "L".join(f"{x:g} {y:g}" for x, y in pts))
    return "".join(parts)

def proj_pt(pr, lon, lat):
    return [round((lon - pr.x0) * pr.k * pr.s, 1), round((pr.y1 - lat) * pr.s, 1)]

# ------------------------------------------------------------------ улицы
def load_osm_lines(area_wgs):
    x0, y0, x1, y1 = area_wgs.bounds
    feats = []
    with open(B("tiles", "l_roads.geojsonseq"), encoding="utf-8") as f:
        for line in f:
            if '"name"' not in line:
                continue
            ft = json.loads(line)
            p = ft["properties"]
            if p.get("class") in ("path", "track", "service") or not p.get("name"):
                continue
            g = shape(ft["geometry"])
            bx = g.bounds
            if bx[2] < x0 or bx[0] > x1 or bx[3] < y0 or bx[1] > y1:
                continue
            feats.append({"name": p["name"], "geometry": g})
    g = gpd.GeoDataFrame(feats, geometry="geometry", crs=4326)
    g = g[g.intersects(area_wgs)].copy()
    g["geometry"] = g.geometry.intersection(area_wgs)
    return g[~g.geometry.is_empty]

def build_streets(area_wgs, area_utm):
    v = gpd.read_parquet(B("ine", "ine_vias.parquet"), columns=["name", "urban", "length_m", "geometry"])
    v = v[v.urban & v.name.notna() & (v.name.astype(str).str.strip() != "")]
    v = v[v.intersects(area_wgs)].to_crs(UTM)
    v = v[v.geometry.representative_point().within(area_utm)]
    o = load_osm_lines(area_wgs).to_crs(UTM)

    def entities(gdf, src, namefix):
        out = []
        gdf = gdf.assign(k=gdf["name"].map(nkey))
        for k, gg in gdf.groupby("k"):
            if not k:
                continue
            lines = [l for g in gg.geometry for l in as_lines(g)]
            names = Counter(namefix(n) for n in gg["name"])
            for grp in split_far(lines):
                out.append({"key": k, "src": src, "geom": unary_union(grp), "names": names})
        return out

    ine = entities(v, "ine", clean_ine_street)
    osm = entities(o, "osm", lambda n: re.sub(r"\s+", " ", str(n)).strip())
    # 1) одинаковый ключ и рядом
    streets = [{"ine": e, "osm": []} for e in ine]
    tree = STRtree([e["geom"] for e in ine])
    rest = []
    for oe in osm:
        cands = [i for i in tree.query(oe["geom"].buffer(100)) if ine[i]["key"] == oe["key"]]
        if cands:
            streets[cands[0]]["osm"].append(oe)
        else:
            rest.append(oe)
    # 2) по геометрии: ≥ 50% длины линии OSM в 15 м от улицы INE → та же улица под другим названием
    rest2 = []
    for oe in rest:
        best, share = None, 0
        for i in tree.query(oe["geom"].buffer(15)):
            s = oe["geom"].intersection(ine[i]["geom"].buffer(15)).length / max(oe["geom"].length, 1)
            if s > share:
                best, share = i, s
        # другое название — только при уверенном совпадении линий: ≥70% и ≥100 м (иначе это примыкающая улица)
        ok = False
        if best is not None and share >= 0.5:
            sim = fuzz.token_set_ratio(oe["key"], ine[best]["key"])
            ok = sim >= 70 or (share >= 0.7 and oe["geom"].length * share >= 100)
        if ok:
            streets[best]["osm"].append(oe)
        else:
            rest2.append(oe)
    streets += [{"ine": None, "osm": [oe]} for oe in rest2]

    # 3) варианты написания одной улицы (опечатки INE, «Irrazabal/Irrazábal», «Ucracia/Ucrania»):
    #    похожие ключи (ratio ≥ 88 или один ключ — начало другого) и линии ближе 30 м → одна улица
    def key_of(s):
        return (s["ine"] or s["osm"][0])["key"]
    def geom_of(s):
        return unary_union(([s["ine"]["geom"]] if s["ine"] else []) + [e["geom"] for e in s["osm"]])
    G = [geom_of(s) for s in streets]
    K = [key_of(s) for s in streets]
    par = list(range(len(streets)))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    gt = STRtree(G)
    for i, g in enumerate(G):
        for j in gt.query(g.buffer(30)):
            if j <= i or G[i].distance(G[j]) > 30:
                continue
            a, b = K[i], K[j]
            pre = (a.startswith(b + " ") or b.startswith(a + " ")) and min(len(a.split()), len(b.split())) >= 2
            if re.findall(r"\d+", a) != re.findall(r"\d+", b):     # «Pasillo 1» и «Pasillo 2» — разные улицы
                continue
            if fuzz.ratio(a, b) >= 88 or pre:
                par[find(j)] = find(i)
    merged = defaultdict(list)
    for i in range(len(streets)):
        merged[find(i)].append(streets[i])
    streets = []
    for grp in merged.values():
        ines = [s["ine"] for s in grp if s["ine"]]
        ine = None
        if ines:
            names = Counter()
            for e in ines:
                names.update(e["names"])
            ine = {"key": max(ines, key=lambda e: e["geom"].length)["key"], "geom": unary_union([e["geom"] for e in ines]), "names": names}
        streets.append({"ine": ine, "osm": [e for s in grp for e in s["osm"]], "merged": len(grp)})

    out = []
    for s in streets:
        ine_e, osm_es = s["ine"], s["osm"]
        geom = ine_e["geom"] if ine_e else unary_union([e["geom"] for e in osm_es])
        ine_name = ine_e["names"].most_common(1)[0][0] if ine_e else None
        osm_names = Counter()
        for e in osm_es:
            osm_names.update(e["names"])
        osm_name = osm_names.most_common(1)[0][0] if osm_names else None
        diverge = None
        if ine_name and osm_name:
            sim = fuzz.token_set_ratio(" ".join(toks(ine_name, False)), " ".join(toks(osm_name, False)))
            if sim < 70:
                diverge = {"ine": ine_name, "osm": osm_name}
            # «?» в названии INE — потерянная при выгрузке буква (ñ, ó…): показываем написание OSM
            name = osm_name if sim >= 85 or "?" in ine_name else ine_name
        else:
            name = ine_name or osm_name
        if len(name) < 2:
            continue
        out.append({"name": name, "ine_names": sorted(ine_e["names"]) if ine_e else [], "osm_names": sorted(osm_names),
                    "src": (["ine"] if ine_e else []) + (["osm"] if osm_es else []), "diverge": diverge,
                    "variants": s.get("merged", 1),
                    "len_ine": round(ine_e["geom"].length) if ine_e else None,
                    "len_osm": round(unary_union([e["geom"] for e in osm_es]).length) if osm_es else None,
                    "geom": geom})
    return out

# ------------------------------------------------------------------ объекты
LANDMARK = {"parques", "iglesias", "gobierno", "compras", "transporte", "escuelas", "salud", "bancos", "supermercados", "combustible"}

def extras():
    """Контакты и адреса из сырых данных — с указанием источника."""
    osm = gpd.read_parquet(B("osm", "osm_poi.parquet"))
    osm["id"] = "osm:" + osm.osm_type + osm.osm_id.astype(str)
    oe = {}
    for r in osm.itertuples():
        d = {}
        for k in ("phone", "website", "opening_hours"):
            val = getattr(r, k)
            if isinstance(val, str) and val.strip():
                d[k] = val.strip()
        if isinstance(r.addr_street, str) and r.addr_street.strip():
            d["addr"] = r.addr_street.strip() + (f" {r.addr_housenumber}" if isinstance(r.addr_housenumber, str) else "")
        for k in ("name_gn", "alt_name", "brand", "operator"):
            val = getattr(r, k)
            if isinstance(val, str) and val.strip():
                d[k] = val.strip()
        if d:
            oe[r.id] = d
    import duckdb
    src = sorted(__import__("glob").glob(os.path.join(ROOT, "data", "raw", "overture-places", "*", "places_py.parquet")))[-1]
    con = duckdb.connect()
    rows = con.execute(f"""SELECT id, phones, websites, addresses,
                           list_transform(sources, s -> s.update_time) AS upd
                           FROM read_parquet('{src}')""").fetchall()
    ve = {}
    for i, phones, webs, addrs, upd in rows:
        d = {}
        if phones: d["phone"] = phones[0]
        if webs: d["website"] = webs[0]
        if addrs and addrs[0].get("freeform"): d["addr"] = addrs[0]["freeform"]
        u = max([x for x in (upd or []) if x], default=None)
        if u: d["updated"] = u[:10]
        if d:
            ve["ov:" + i] = d
    ine = gpd.read_parquet(B("ine", "ine_poi.parquet"))
    ine = ine[ine.rubric.isin(pc.INE_RUB)].reset_index(drop=True)
    ie = {}
    for idx, r in ine.iterrows():
        d = {}
        for k in ("type", "sector", "category"):
            val = r.get(k)
            if isinstance(val, str) and val.strip():
                d[k] = title_es(val.strip())
        if d:
            ie[f"ine:{idx}"] = d
    return {"osm": oe, "ov": ve, "ine": ie}

def build_objects(area_wgs, area_utm):
    srcs = pc.poi_sources()
    rows = []
    for k, df in srcs.items():
        g = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.lon, df.lat), crs=4326)
        g = g[g.within(area_wgs)]
        # ручные правки рубрик (data/curation/<город>.json → rubric_overrides), напр. по проверке Street View
        cur = os.path.join(ROOT, "data", "curation", f"{CITY}.json")
        if os.path.exists(cur):
            for ov_ in json.load(open(cur, encoding="utf-8")).get("rubric_overrides", []):
                g.loc[g["name"] == ov_["name"], "rubric"] = ov_["rubric"]
        g = g[(g.rubric != "other") & (g.name.astype(str).str.strip() != "")]
        g["src"] = {"poi_ine": "ine", "poi_osm": "osm", "poi_ov": "ov"}[k]
        rows.append(g)
    g = pd.concat(rows, ignore_index=True)
    g = gpd.GeoDataFrame(g, geometry="geometry", crs=4326).to_crs(UTM)
    g["prio"] = g.src.map({"ine": 0, "osm": 1, "ov": 2})
    g["nk"] = g["name"].map(lambda n: " ".join(toks(n, False)))
    # номер школы («Escuela Básica N° 3320» в типе INE, «3320 San Rafael» в OSM) — сильный признак совпадения
    numre = re.compile(r"(?<!\d)(\d{3,5})(?!\d)")
    ORD = {"primera": "1", "segunda": "2", "tercera": "3", "cuarta": "4", "quinta": "5", "sexta": "6", "septima": "7", "octava": "8", "novena": "9", "decima": "10"}
    def comisaria(n):   # «Comisaría 3ra», «COMISARIA NRO 3», «Comisaría Primera» → «3»/«1»
        x = deacc(n)
        m = re.search(r"comisaria\s*(?:nro\.?|n°|no\.?|n)?\s*(\d+)", x) or re.search(r"comisaria\s+(" + "|".join(ORD) + r")\b", x)
        return (ORD.get(m.group(1), m.group(1)) if m else None)
    def num(n, t, r):
        if r == "escuelas":
            return (numre.findall(f"{n} {t}") or [None])[0]
        if r == "policia":
            c = comisaria(f"{n} {t}")
            return f"com{c}" if c else None
        return None
    g["num"] = [num(n, t, r) for n, t, r in zip(g["name"], g["type"].fillna(""), g.rubric)]
    g = g.sort_values(["prio", "id"]).reset_index(drop=True)
    xy = np.c_[g.geometry.x, g.geometry.y]
    clusters, manual = [], []
    owner = {}
    anchors = []        # (x, y) первого члена кластера
    for i, r in g.iterrows():
        best = None
        if anchors:
            t = cKDTree(np.array(anchors))
            for j in t.query_ball_point(xy[i], 150):
                cl = clusters[j]
                # этап 5: из одного источника в объект попадает одна запись — кроме явных дублей внутри источника
                # (узел и контур OSM с тем же названием); иначе цепочкой склеивались соседние школы INE
                ss = [cl["nks"][k] for k, m in enumerate(cl["members"]) if m["src"] == r.src]
                if ss and max(fuzz.token_sort_ratio(r.nk, m) for m in ss) < 95:
                    continue
                # разные номера (школа № 1234 / № 5678, комиссариат 12 / 17) — разные объекты
                if isinstance(r.num, str) and cl["nums"] and r.num not in cl["nums"]:
                    continue
                same = cl["rubric0"] == r.rubric
                sims = [fuzz.token_set_ratio(r.nk, m) if same else fuzz.token_sort_ratio(r.nk, m) for m in cl["nks"]]
                sim = max(sims)
                d = math.dist(xy[i], anchors[j])
                num_eq = isinstance(r.num, str) and r.num in cl["nums"]
                if (same and (sim >= 80 or num_eq)) or (not same and sim >= 90):
                    if best is None or d < best[1]:
                        best = (j, d)
                elif same and d <= 50 and 60 <= sim < 80:
                    manual.append({"a": r["name"], "a_src": r.src, "b": cl["members"][0]["name"], "b_src": cl["members"][0]["src"],
                                   "dist_m": round(d), "sim": round(sim)})
        if best is None:
            clusters.append({"members": [], "nks": [], "nums": set(), "rubric0": r.rubric})
            anchors.append(tuple(xy[i]))
            best = (len(clusters) - 1, 0)
        cl = clusters[best[0]]
        cl["members"].append({"id": r.id, "src": r.src, "name": r["name"], "rubric": r.rubric, "type": r.type, "x": xy[i][0], "y": xy[i][1]})
        cl["nks"].append(r.nk)
        if isinstance(r.num, str):
            cl["nums"].add(r.num)
    # ручная модерация: data/curation/<город>.json
    cur = os.path.join(ROOT, "data", "curation", f"{CITY}.json")
    decided = set()
    if os.path.exists(cur):
        pairs = json.load(open(cur, encoding="utf-8"))["pairs"]
        where = {}
        for ci, cl in enumerate(clusters):
            for m in cl["members"]:
                where.setdefault(m["name"], []).append(ci)
        for p in pairs:
            decided.add(frozenset((p["a"], p["b"])))
            if p["decision"] != "merge":
                continue
            ca, cb = where.get(p["a"], []), where.get(p["b"], [])
            if not ca or not cb:
                print("  модерация: пара не найдена —", p["a"], "/", p["b"]); continue
            i, j = ca[0], cb[0]
            if i == j or clusters[j] is None or clusters[i] is None:
                continue
            clusters[i]["members"] += clusters[j]["members"]; clusters[i]["nks"] += clusters[j]["nks"]
            for m in clusters[j]["members"]:
                where[m["name"]] = [i if x == j else x for x in where[m["name"]]]
            clusters[j] = None
    clusters = [c for c in clusters if c is not None]
    for m in manual:
        m["decided"] = frozenset((m["a"], m["b"])) in decided
    return clusters, manual

CITY = "encarnacion"

# Перепись 2022 (INE, экономические единицы): вид деятельности → рубрика. Только для оценки полноты рубрик.
CENSUS_RUB = {
    "farmacias": lambda d: "FARMAC" in d,
    "combustible": lambda d: d.startswith("ESTACION DE SERVICIO"),
    "alojamiento": lambda d: d in ("HOTEL", "HOSPEDAJE", "HOSTAL", "POSADA", "APART HOTEL", "MOTEL", "HOSTEL", "PENSION"),
    "supermercados": lambda d: d in ("SUPERMERCADO", "AUTOSERVICIO", "MINI MERCADO", "MINIMERCADO", "HIPERMERCADO"),
    "bancos": lambda d: d in ("BANCO", "CASA DE CAMBIO", "CASA DE CAMBIOS", "CAMBIOS"),
    "escribanias": lambda d: "ESCRIBAN" in d or "NOTAR" in d,   # «ESCRIBANIA», «ESCRIBANIA Y NOTARIA», «NOTARIADO»…
    "gastronomia": lambda d: d in ("RESTAURANTE", "PIZZERIA", "HAMBURGUESERIA", "COMEDOR", "LOMITERIA", "CAFETERIA", "BAR",
                                   "HELADERIA", "CHURRASQUERIA", "PARRILLADA", "COPETIN", "CONFITERIA", "SANDWICHERIA"),
}

def census_units(districts):
    import glob
    out = Counter()
    for dp in sorted({d[:2] for d in districts}):
        f = sorted(glob.glob(os.path.join(ROOT, "data", "raw", "ine", "*", f"py-ine-unidades_economicas-{dp}-*.zip")))[-1]
        g = gpd.read_file(f"zip://{f}", encoding="utf-8", ignore_geometry=True)
        # в Асунсьоне поле distrito — номер зоны, а не код дистрикта: берём весь департамент «00»
        g = g if dp == "00" else g[(g.dpto + g.distrito).isin(districts)]
        for d in g.descref.fillna("").str.strip().str.upper():
            for r, fn in CENSUS_RUB.items():
                if fn(d):
                    out[r] += 1
    return dict(out)

def main(city="encarnacion"):
    global CITY
    CITY = city
    cfg = CITIES[city]
    t = gpd.read_parquet(B("ine", "territorios.parquet"))
    area_wgs = unary_union(t[t.code.isin(cfg["districts"])].geometry)
    area_utm = gpd.GeoSeries([area_wgs], crs=4326).to_crs(UTM).iloc[0]
    bar = t[(t.level == "barrio_localidad") & t.code.str[:4].isin(cfg["districts"])][["code", "name", "geometry"]].to_crs(UTM)

    print("улицы…")
    streets = build_streets(area_wgs, area_utm)
    print("объекты…")
    clusters, manual = build_objects(area_wgs, area_utm)
    ex = extras()

    # --- улицы: id, slug, барио, перекрёстки
    sgeom = [s["geom"] for s in streets]
    stree = STRtree(sgeom)
    slug_count = Counter(slugify(s["name"]) for s in streets)
    used = set()
    for i, s in enumerate(streets):
        s["id"] = i
        hits = [(bar.iloc[j]["code"], s["geom"].intersection(bar.geometry.iloc[j]).length) for j in
                bar.sindex.query(s["geom"], predicate="intersects")]
        hits = sorted([h for h in hits if h[1] >= 30], key=lambda h: -h[1])
        s["barrios"] = [h[0] for h in hits]
        base = slugify(s["name"])
        sl = base
        if slug_count[base] > 1:
            bname = bar.set_index("code").loc[s["barrios"][0], "name"] if s["barrios"] else ""
            sl = f"{base}-{slugify(bname)}" if bname else base
        n = 2
        while sl in used:
            sl = f"{base}-{n}"; n += 1
        used.add(sl); s["slug"] = sl
    crosses = []      # (i, j, Point)
    for i, g in enumerate(sgeom):
        for j in stree.query(g, predicate="intersects"):
            if j <= i:
                continue
            inter = g.intersection(sgeom[j])
            if inter.is_empty:
                continue
            pts = [inter] if inter.geom_type == "Point" else [p for p in getattr(inter, "geoms", []) if p.geom_type == "Point"]
            if not pts:
                pts = [inter.representative_point()]
            for p in pts:
                crosses.append((i, j, p))
    cross_by = defaultdict(dict)
    cross_pts = gpd.GeoSeries([c[2] for c in crosses], crs=UTM).to_crs(4326)
    for (i, j, p), pw in zip(crosses, cross_pts):
        cross_by[i].setdefault(j, [r5(pw.x), r5(pw.y)])
        cross_by[j].setdefault(i, [r5(pw.x), r5(pw.y)])
    cxy = np.array([[c[2].x, c[2].y] for c in crosses]) if crosses else np.zeros((0, 2))
    ctree = cKDTree(cxy) if len(cxy) else None

    # --- объекты
    stops = gpd.read_parquet(B("osm", "osm_poi.parquet"))
    stops = stops[((stops.highway == "bus_stop") | (stops.public_transport == "platform")) & stops.within(area_wgs.buffer(0.01))]
    stops["id"] = "osm:" + stops.osm_type + stops.osm_id.astype(str)
    stops = stops.to_crs(UTM)
    sxy = np.c_[stops.geometry.x, stops.geometry.y] if len(stops) else np.zeros((0, 2))
    stree_bus = cKDTree(sxy) if len(sxy) else None
    # линии OSM у остановки: остановка — участник маршрута или линия проходит в 25 м
    stop_lines = [set() for _ in range(len(stops))]
    bl_path = B("osm", "osm_bus_lines.parquet")
    if os.path.exists(bl_path) and len(stops):
        bl = gpd.read_parquet(bl_path)
        bl = bl[bl.intersects(area_wgs.buffer(0.02))].to_crs(UTM)
        sid = {int(i[5:]): k for k, i in enumerate(stops["id"]) if i.startswith("osm:n")}
        for r in bl.itertuples():
            ref = r.ref.strip() if isinstance(r.ref, str) else ""; nm = r.name.strip() if isinstance(r.name, str) else ""
            lab = ref if ref and (len(ref) <= 8 or not nm) else nm   # «64INTERNAC» → название линии
            if not lab:
                continue
            for x in (r.stops or "").split(","):
                if x and int(x) in sid:
                    stop_lines[sid[int(x)]].add(lab)
            for k in stops.sindex.query(r.geometry.buffer(25), predicate="intersects"):
                stop_lines[k].add(lab)

    objs = []
    for cl in clusters:
        mem = cl["members"]
        by = {m["src"]: m for m in sorted(mem, key=lambda m: {"ine": 0, "osm": 1, "ov": 2}[m["src"]])}
        name_m = by.get("osm") or by.get("ine") or by.get("ov")
        pos_m = by.get("osm") or by.get("ine") or by.get("ov")
        rub_m = by.get("ine") or by.get("osm") or by.get("ov")
        objs.append({"name": name_m["name"] if name_m["src"] != "ine" else title_es(name_m["name"]),
                     "rubric": rub_m["rubric"], "x": pos_m["x"], "y": pos_m["y"],
                     "sources": [{"src": m["src"], "id": m["id"], "name": m["name"] if m["src"] != "ine" else title_es(m["name"]),
                                  "type": m["type"] or ""} for m in mem]})
    oxy = np.array([[o["x"], o["y"]] for o in objs])
    otree = cKDTree(oxy)
    opts = gpd.GeoSeries(gpd.points_from_xy(oxy[:, 0], oxy[:, 1]), crs=UTM)
    owgs = opts.to_crs(4326)
    bj = gpd.sjoin(gpd.GeoDataFrame(geometry=opts), bar, predicate="within", how="left")
    bj = bj[~bj.index.duplicated()]
    slug_used = set(); oslug_count = Counter(slugify(o["name"]) for o in objs)
    for k, o in enumerate(objs):
        o["id"] = k
        o["lon"], o["lat"] = r5(owgs.iloc[k].x), r5(owgs.iloc[k].y)
        o["barrio"] = bj.loc[k, "code"] if isinstance(bj.loc[k, "code"], str) else None
        p = opts.iloc[k]
        # ближайшая улица
        si = stree.nearest(p)
        d = sgeom[si].distance(p) if si is not None else 1e9
        o["street"] = int(si) if d <= 100 else None
        o["street_m"] = round(d) if d <= 100 else None
        # ближайший перекрёсток (сначала — на своей улице)
        o["cross"] = None
        if ctree is not None:
            idx = ctree.query_ball_point([o["x"], o["y"]], 250)
            best = None
            for c in idx:
                i, j, cp = crosses[c]
                dd = cp.distance(p)
                bonus = 0 if o["street"] in (i, j) else 60
                if best is None or dd + bonus < best[0]:
                    best = (dd + bonus, i, j, dd)
            if best:
                a, b = (best[1], best[2]) if best[1] == o["street"] else (best[2], best[1])
                o["cross"] = {"a": a, "b": b, "m": round(best[3])}
        # ориентиры
        lm = []
        for dd, j in zip(*map(np.atleast_1d, otree.query([o["x"], o["y"]], k=min(40, len(objs))))):
            if j == k or dd > 400 or objs[j]["rubric"] not in LANDMARK or objs[j]["rubric"] == o["rubric"]:
                continue
            lm.append({"id": int(j), "m": round(dd)})
            if len(lm) == 3:
                break
        o["landmarks"] = lm
        # остановки OSM
        bs = []
        if stree_bus is not None:
            for dd, j in zip(*map(np.atleast_1d, stree_bus.query([o["x"], o["y"]], k=min(3, len(sxy))))):
                if np.isfinite(dd) and dd <= 600:
                    nm = stops.iloc[j]["name"]
                    bs.append({"name": nm if isinstance(nm, str) else None, "m": round(dd), "id": stops.iloc[j]["id"],
                               "lines": sorted(stop_lines[j], key=lambda x: (len(x), x))[:12]})
        o["stops"] = bs
        # инфраструктура в 500 м
        cnt = Counter(objs[j]["rubric"] for j in otree.query_ball_point([o["x"], o["y"]], 500) if j != k)
        o["near"] = dict(cnt)
        # контакты по источникам
        info = []
        for s in o["sources"]:
            e = ex[s["src"]].get(s["id"])
            if e:
                info.append({"src": s["src"], **e})
        o["info"] = info
        base = slugify(o["name"]); sl = base
        if oslug_count[base] > 1 and o["street"] is not None:
            sl = f"{base}-{streets[o['street']]['slug']}"
        n = 2
        while sl in slug_used:
            sl = f"{base}-{n}"; n += 1
        slug_used.add(sl); o["slug"] = sl
        del o["x"], o["y"]

    # --- улицы: объекты, геометрия, мини-карта
    keyd = cfg["districts"][0]
    with gzip.open(os.path.join(OUT, "territorios.json.gz"), "rt", encoding="utf-8") as f:
        terr = json.load(f)
    mp = terr["maps"][keyd]
    pr = Proj(t[t.code == keyd].geometry.iloc[0].bounds)
    assert abs(pr.W - mp["w"]) < 0.01 and abs(pr.H - mp["h"]) < 0.5, "проекция мини-карты не совпала"
    by_street = defaultdict(list)
    for o in objs:
        if o["street"] is not None:
            by_street[o["street"]].append(o["id"])
        o["mm"] = proj_pt(pr, o["lon"], o["lat"])
    # номера домов OSM по улицам: addr:street совпадает с названием улицы и точка в 60 м от неё
    ad = gpd.read_parquet(B("osm", "osm_addr.parquet"), columns=["housenumber", "street", "geometry"])
    ad = ad[ad.housenumber.notna() & ad.street.notna()]
    ad = ad[ad.within(area_wgs)].to_crs(UTM)
    ad["k"] = ad.street.map(nkey)
    for i, s in enumerate(streets):
        keys = {nkey(n) for n in s["ine_names"] + s["osm_names"] + [s["name"]]}
        cand = ad[ad.k.isin(keys)]
        if len(cand):
            cand = cand[cand.distance(sgeom[i]) <= 60]
        nums = sorted({int(m) for m in cand.housenumber.astype(str).str.extract(r"(\d+)")[0].dropna()})
        s["addr"] = {"n": len(cand), "min": nums[0], "max": nums[-1]} if nums else None
    sw = gpd.GeoSeries(sgeom, crs=UTM).to_crs(4326)
    for s, gw in zip(streets, sw):
        s["coords"] = to_wgs_coords(s["geom"])
        s["bbox"] = [r5(v) for v in gw.bounds]
        c = gw.interpolate(0.5, normalized=True) if gw.geom_type == "LineString" else gw.representative_point()
        s["lon"], s["lat"] = r5(c.x), r5(c.y)
        s["mm"] = proj_line(pr, s["coords"])
        s["cross"] = sorted(cross_by.get(s["id"], {}).items(), key=lambda kv: streets[kv[0]]["name"])
        s["objects"] = by_street.get(s["id"], [])
        s["len_m"] = s["len_ine"] or s["len_osm"]
        del s["geom"]

    meta = {"city": city, "name": cfg["name"], "census_units": census_units(cfg["districts"]), "districts": cfg["districts"], "map_key": keyd,
            "terr_meta": terr["meta"], "manual_pairs": [m for m in manual if not m["decided"]], "manual_decided": sum(1 for m in manual if m["decided"]),
            "counts": {"streets": len(streets), "objects": len(objs),
                       "streets_both": sum(1 for s in streets if len(s["src"]) == 2),
                       "streets_ine_only": sum(1 for s in streets if s["src"] == ["ine"]),
                       "streets_osm_only": sum(1 for s in streets if s["src"] == ["osm"]),
                       "streets_diverge": sum(1 for s in streets if s["diverge"]),
                       "objects_by_rubric": dict(Counter(o["rubric"] for o in objs)),
                       "objects_multi_source": sum(1 for o in objs if len({s["src"] for s in o["sources"]}) > 1),
                       "bus_stops": int(len(stops)),
                       "stops_with_lines": sum(1 for x in stop_lines if x),
                       "streets_with_addr": sum(1 for s in streets if s.get("addr")),
                       "addr_points": sum(s["addr"]["n"] for s in streets if s.get("addr"))}}
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, f"ciudad-{city}.json.gz")
    with gzip.open(out, "wt", encoding="utf-8") as f:
        json.dump({"meta": meta, "streets": streets, "objects": objs}, f, ensure_ascii=False, separators=(",", ":"),
                  default=lambda v: v.item() if hasattr(v, "item") else str(v))
    print(json.dumps(meta["counts"], ensure_ascii=False, indent=1))
    print("ручная проверка пар:", len(manual), "→", out, os.path.getsize(out) // 1024, "KB")

if __name__ == "__main__":
    args = sys.argv[1:] or ["encarnacion"]
    for c in (list(CITIES) if args == ["all"] else args):
        print("==", c)
        main(c)
