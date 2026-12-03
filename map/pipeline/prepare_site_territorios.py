#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data/build → site/build-scripts/data/territorios.json.gz — всё, что нужно генератору страниц
территорий (этап 2). Генератор сайта после этого работает только на стандартной библиотеке Python.

Для каждой территории: код, slug-путь, название, родитель, перепись 2022, мини-карта (SVG-пути),
дочерние территории, ближайшие школы / медучреждения / полиция (INE), муниципалитет (INE),
улицы дистрикта (INE, городские, с названием). Источники и даты — в блоке meta.
"""
import gzip, json, math, os, re, unicodedata
from collections import defaultdict
import numpy as np
import pandas as pd
import geopandas as gpd
from scipy.spatial import cKDTree
from shapely.geometry import box

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = lambda *p: os.path.join(ROOT, "data", "build", *p)
OUT = os.path.join(ROOT, "site", "build-scripts", "data")
UTM = "EPSG:32721"

# Русские названия департаментов — по испанскому названию, не по коду (коды 16/17 легко перепутать)
DEP_RU = {"ASUNCION": "Асунсьон", "CONCEPCION": "Консепсьон", "SAN PEDRO": "Сан-Педро", "CORDILLERA": "Кордильера",
          "GUAIRA": "Гуайра", "CAAGUAZU": "Каагуасу", "CAAZAPA": "Каасапа", "ITAPUA": "Итапуа", "MISIONES": "Мисьонес",
          "PARAGUARI": "Парагуари", "ALTO PARANA": "Альто-Парана", "CENTRAL": "Сентраль", "NEEMBUCU": "Ньеэмбуку",
          "AMAMBAY": "Амамбай", "CANINDEYU": "Канендию", "PRESIDENTE HAYES": "Пресиденте-Аес",
          "ALTO PARAGUAY": "Альто-Парагвай", "BOQUERON": "Бокерон"}
# Устоявшиеся русские названия городов (решение 05.10.2026: Асунсьон, Энкарнасьон, Сьюдад-дель-Эсте)
DIS_RU = {"0000": "Асунсьон", "0701": "Энкарнасьон", "1001": "Сьюдад-дель-Эсте"}
SMALL = {"de", "del", "la", "las", "los", "el", "y", "e", "en", "a"}
ROMAN = re.compile(r"^(i{1,3}|iv|v|vi{0,3}|ix|x{1,3}|xi{0,3})$", re.I)

def title_es(s):
    if not isinstance(s, str):
        return s
    out = []
    for i, w in enumerate(s.lower().split()):
        if ROMAN.match(w):
            out.append(w.upper())
        elif i > 0 and w in SMALL:
            out.append(w)
        else:
            out.append("-".join(p[:1].upper() + p[1:] for p in w.split("-")))
    return " ".join(out)

def expand(n):
    """Сокращения INE в названиях: «COM INDIG» → «Comunidad Indígena», «ASENT.» → «Asentamiento»."""
    n = re.sub(r"^COM\.? INDIG\.?\b", "COMUNIDAD INDÍGENA", n)
    n = re.sub(r"^ASENT\.?\s", "ASENTAMIENTO ", n)
    return n

def slugify(s):
    s = unicodedata.normalize("NFD", str(s).lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "x"

def num(v):
    try:
        if v is None or (isinstance(v, float) and math.isnan(v)):
            return None
        return int(round(float(v)))
    except (TypeError, ValueError):
        return None

class Proj:
    """Локальная равнопромежуточная проекция bbox → viewBox 0..W (высота по пропорции)."""
    def __init__(self, bounds, W=320, pad=0.04):
        x0, y0, x1, y1 = bounds
        dx, dy = (x1 - x0) or 1e-6, (y1 - y0) or 1e-6
        x0 -= dx * pad; x1 += dx * pad; y0 -= dy * pad; y1 += dy * pad
        self.k = math.cos(math.radians((y0 + y1) / 2))
        self.x0, self.y1 = x0, y1
        self.s = W / ((x1 - x0) * self.k)
        self.W, self.H = W, round((y1 - y0) * self.s, 1)
        self.tol = max(x1 - x0, y1 - y0) / 250

    def path(self, geom):
        if geom is None or geom.is_empty:
            return ""
        g = geom.simplify(self.tol, preserve_topology=True)
        polys = [g] if g.geom_type == "Polygon" else list(getattr(g, "geoms", []))
        parts = []
        for p in polys:
            if p.geom_type != "Polygon" or p.area < (self.tol ** 2) * 0.5:
                continue
            for ring in [p.exterior] + list(p.interiors):
                pts = [(round((x - self.x0) * self.k * self.s, 1), round((self.y1 - y) * self.s, 1)) for x, y in ring.coords]
                if len(pts) >= 3:
                    parts.append("M" + "L".join(f"{x:g} {y:g}" for x, y in pts) + "Z")
        return "".join(parts)

def main():
    os.makedirs(OUT, exist_ok=True)
    t = gpd.read_parquet(B("ine", "territorios.parquet"))
    poi = gpd.read_parquet(B("ine", "ine_poi.parquet"))
    vias = gpd.read_parquet(B("ine", "ine_vias.parquet"), columns=["name", "type", "urban", "dpto", "district_name", "length_m", "geometry"])

    dep = t[t.level == "departamento"].copy(); dis = t[t.level == "distrito"].copy(); bar = t[t.level == "barrio_localidad"].copy()
    # население департамента = сумма дистриктов (перепись 2022)
    dep_pop = dis.groupby("dpto")[[c for c in dis.columns if c.startswith("c_pob") and c != "c_pob7"] + ["c_viv1", "c_viv2", "c_viv4", "c_viv48"]].sum(min_count=1)

    recs = {}
    # slugs
    # проверки целостности: пустые названия и потерянные родители останавливают сборку
    assert t["name"].notna().all(), f"пустые названия: {int(t['name'].isna().sum())}"
    assert t.loc[t.level != "departamento", "parent_code"].notna().all(), "территории без родителя"
    t["name"] = t["name"].map(expand)
    dep = t[t.level == "departamento"].copy(); dis = t[t.level == "distrito"].copy(); bar = t[t.level == "barrio_localidad"].copy()
    dep_slug = {r.code: slugify(r.name) for r in dep.itertuples()}
    dis_slug = {}
    for dp, grp in dis.groupby("dpto"):
        seen = defaultdict(int)
        for r in grp.sort_values("code").itertuples():
            s = slugify(r.name); seen[s] += 1
            dis_slug[r.code] = s if seen[s] == 1 else f"{s}-{r.code[-2:]}"
    bar_slug = {}
    for pc, grp in bar.groupby("parent_code"):
        counts = grp.name.map(slugify).value_counts()
        for r in grp.itertuples():
            s = slugify(r.name)
            bar_slug[r.code] = s if counts[s] == 1 else f"{s}-{r.code[-4:]}"

    # Асунсьон — столица вне департаментов: у неё один «дистрикт», поэтому страница департамента
    # не делается, а дистрикт живёт по адресу /asuncion/ (барио — /asuncion/<барио>/).
    def path_of(r):
        if r.level == "departamento":
            return [dep_slug[r.code]]
        if r.level == "distrito":
            return [dep_slug[r.dpto]] if r.dpto == "00" else [dep_slug[r.dpto], dis_slug[r.code]]
        if r.dpto == "00":
            return [dep_slug[r.dpto], bar_slug[r.code]]
        return [dep_slug[r.dpto], dis_slug[r.parent_code], bar_slug[r.code]]

    # ближайшие объекты INE
    poi_u = poi.to_crs(UTM)
    xy = lambda g: np.column_stack([g.geometry.x.values, g.geometry.y.values])
    trees = {}
    for rub in ["educacion", "salud_publica", "policia"]:
        sub = poi_u[poi_u.rubric == rub].reset_index(drop=True)
        trees[rub] = (cKDTree(xy(sub)), sub)
    reps = t.to_crs(UTM).geometry.representative_point()
    t["px"], t["py"] = reps.x.values, reps.y.values
    t["area_"] = t.to_crs(UTM).area.values / 1e6
    t_ll = t.geometry.representative_point()
    t["lon_"], t["lat_"] = t_ll.x.values, t_ll.y.values

    def nearest(rub, x, y, k):
        tree, sub = trees[rub]
        d, i = tree.query([x, y], k=k)
        d, i = np.atleast_1d(d), np.atleast_1d(i)
        out = []
        for dd, ii in zip(d, i):
            r = sub.iloc[ii]
            out.append({"name": title_es(r["name"]) if isinstance(r["name"], str) else None, "type": title_es(r["type"]) if isinstance(r["type"], str) else None,
                        "sector": title_es(r["sector"]) if isinstance(r["sector"], str) else None, "km": round(float(dd) / 1000, 1)})
        return out

    # счётчики — пространственно (точка в полигоне): коды барио в слоях объектов INE не совпадают
    # с BARLOC_2025 (напр. в Асунсьоне поле DISTRITO у объектов — номер зоны, а не «00»)
    pts = poi[poi.rubric.isin(["educacion", "salud_publica", "policia"])][["rubric", "geometry"]]
    def count_in(level):
        polys = t[t.level == level][["code", "geometry"]]
        j = gpd.sjoin(pts, polys, predicate="within")
        j = j[~j.index.duplicated()]
        return j.groupby(["code", "rubric"]).size()
    cnt_bar, cnt_dis, cnt_dep = count_in("barrio_localidad"), count_in("distrito"), count_in("departamento")
    get = lambda s, k: int(s.get(k, 0))

    # муниципальные здания INE (Municipalidades): тип (Municipalidad, Junta Municipal, …) в границах дистрикта
    muni = poi[poi.rubric == "municipalidad"].copy()
    muni["kind"] = muni["type"].astype(str)
    mj = gpd.sjoin(muni, dis[["code", "geometry"]], predicate="within")
    muni_by_dis = {}
    for code, g in mj.groupby("code"):
        order = {"MUNICIPALIDAD": 0, "PALACETE MUNICIPAL": 1, "JUNTA MUNICIPAL": 2}
        g = g.assign(o=g.kind.map(lambda k: order.get(k, 9))).sort_values("o")
        muni_by_dis[code] = [{"type": title_es(k), "name": title_es(n) if isinstance(n, str) else None,
                              "lon": round(pt.x, 5), "lat": round(pt.y, 5)} for k, n, pt in zip(g.kind, g["name"], g.geometry)]

    # улицы дистриктов: городские сегменты INE с названием, уникальные названия (по дистрикту — пространственно)
    vu = vias[vias.urban & vias.name.notna() & (vias.name.astype(str).str.strip() != "")].copy()
    vu["pt"] = vu.geometry.representative_point(); vu = vu.set_geometry("pt")
    vj = gpd.sjoin(vu[["name", "length_m", "pt"]], dis[["code", "geometry"]], predicate="within")
    streets = {}
    for code, g in vj.groupby("code"):
        agg = g.groupby(g.name.map(lambda s: re.sub(r"\s+", " ", s).strip().upper()))["length_m"].sum()
        streets[code] = sorted(([title_es(n), int(round(l))] for n, l in agg.items()), key=lambda x: slugify(x[0]))

    # мини-карты
    country = dep.dissolve().geometry.iloc[0]
    geoms = dict(zip(t.code, t.geometry))
    kids = defaultdict(list)
    for r in t.itertuples():
        if r.level == "distrito":
            kids[r.dpto].append(r.code)
        elif r.level == "barrio_localidad":
            kids[r.parent_code].append(r.code)

    # мини-карты: одна проекция на родителя; пути детей считаются один раз и переиспользуются
    maps = {}
    def build_map(key, outer, child_codes, with_children=True):
        pr = Proj(outer.bounds)
        maps[key] = {"w": pr.W, "h": pr.H, "ctx": pr.path(outer),
                     "kids": {c: pr.path(geoms[c]) for c in child_codes} if with_children else {}}
    build_map("PY", country, list(dep.code))
    for dp in dep.code:
        build_map(dp, geoms[dp], kids[dp])
    for dc in dis.code:
        build_map(dc, geoms[dc], kids[dc], with_children=len(kids[dc]) <= 200)
    def own_path(code, key):
        if code in maps[key]["kids"]:
            return None  # возьмётся из kids
        pr = Proj(geoms[key].bounds) if key != "PY" else Proj(country.bounds)
        return pr.path(geoms[code])
    def minimap(r):
        key = "PY" if r.level == "departamento" else (r.dpto if r.level == "distrito" else r.parent_code)
        return {"key": key, "self": own_path(r.code, key)}

    def census(r):
        get_ = lambda f: num(getattr(r, "c_" + f, None))
        c = {f: get_(f) for f in ["pob1", "pob2", "pob3", "pob4", "pob5", "pob6", "viv1", "viv2", "viv4", "viv48"]}
        c["pob7"] = (lambda v: None if v is None or (isinstance(v, float) and math.isnan(v)) else float(v))(getattr(r, "c_pob7", None))
        return c if any(v is not None for v in c.values()) else None

    for r in t.itertuples():
        rec = {"code": r.code, "level": r.level, "name": title_es(r.name), "name_raw": r.name, "path": path_of(r),
               "parent": None if r.level == "departamento" else (r.dpto if r.level == "distrito" else r.parent_code),
               "dpto": r.dpto, "zone": r.zone, "urban": None if r.urban is None else bool(r.urban),
               "lon": round(float(r.lon_), 5), "lat": round(float(r.lat_), 5),
               "area_km2": round(float(r.area_), 2),
               "bbox": [round(float(x), 4) for x in geoms[r.code].bounds],   # для интерактивной карты (этап 3)
               "map": minimap(r)}
        if r.level == "departamento":
            rec["name_ru"] = DEP_RU.get(slugify(r.name).replace("-", " ").upper())
            p = dep_pop.loc[r.code] if r.code in dep_pop.index else None
            rec["census"] = None if p is None else {k.replace("c_", ""): num(v) for k, v in p.items()}
            rec["counts"] = {k: get(cnt_dep, (r.code, k)) for k in ["educacion", "salud_publica", "policia"]}
        elif r.level == "distrito":
            rec["name_ru"] = DIS_RU.get(r.code)
            rec["census"] = census(r)
            rec["law"] = getattr(r, "c_justificac", None) if isinstance(getattr(r, "c_justificac", None), str) else None
            rec["counts"] = {k: get(cnt_dis, (r.code, k)) for k in ["educacion", "salud_publica", "policia"]}
            rec["municipalidad"] = muni_by_dis.get(r.code)
            rec["streets"] = streets.get(r.code, [])
        else:
            rec["census"] = census(r)
            rec["counts"] = {k: get(cnt_bar, (r.code, k)) for k in ["educacion", "salud_publica", "policia"]}
            rec["near"] = {"educacion": nearest("educacion", r.px, r.py, 5), "salud_publica": nearest("salud_publica", r.px, r.py, 3),
                           "policia": nearest("policia", r.px, r.py, 1)}
        recs[r.code] = rec
    for code, ks in kids.items():
        recs[code]["children"] = sorted(ks, key=lambda c: slugify(recs[c]["name"]))

    meta = {
        "built": pd.Timestamp.now().date().isoformat(),
        "sources": {
            "territorios": {"name": "INE — Departamentos, Distritos, Barrios/Localidades (BARLOC_2025)", "date": "2026-03-23 / 2026-07-15 / 2026-09-15"},
            "censo": {"name": "INE — Censo Nacional de Población y Viviendas 2022 (resultados por barrio/localidad y distrito)", "date": "2026-03-25 / 2026-08-13"},
            "poi": {"name": "INE — Locales educativos, Puestos de salud públicos, Puestos policiales, Municipalidades", "date": "2025-08-01 / 2026-02-05 / 2023-12-14"},
            "vias": {"name": "INE — Vías Paraguay 2022", "date": "2023-11-06"},
        },
        "fetched_at": "2026-10-05",
    }
    data = {"meta": meta, "maps": maps, "territorios": recs}
    with gzip.open(os.path.join(OUT, "territorios.json.gz"), "wt", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print("territorios:", len(recs), "→", os.path.getsize(os.path.join(OUT, "territorios.json.gz")) // 1024, "KB")

if __name__ == "__main__":
    main()
