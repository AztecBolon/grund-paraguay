#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Объекты для карты и поиска — отдельно по источникам (INE / OSM / Overture), только внутри Парагвая.

Рубрики карты: escuelas, salud, farmacias, bancos, supermercados, gastronomia, policia, gobierno, transporte,
alojamiento, combustible, iglesias, compras, parques (пилот этапа 4, приняты 08.10.2026), escribanias (этап 6), other.
Порог Overture (калибровка этапа 1): 0,5 — farmacias, bancos, salud, escuelas; 0,7 — остальные.
Слияние источников не делается здесь (ODbL): дубликаты убираются при показе (≤150 м и похожее название).
"""
import os
import pandas as pd
import geopandas as gpd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = lambda *p: os.path.join(ROOT, "data", "build", *p)

INE_RUB = {"educacion": "escuelas", "salud_publica": "salud", "policia": "policia", "municipalidad": "gobierno", "gobernacion": "gobierno",
           "plaza_parque": "parques"}

def osm_rubric(k, v):
    if k == "amenity":
        if v in ("school", "kindergarten", "college", "university"): return "escuelas"
        if v in ("hospital", "clinic", "doctors", "dentist"): return "salud"
        if v == "pharmacy": return "farmacias"
        if v in ("bank", "atm", "bureau_de_change"): return "bancos"
        if v in ("restaurant", "cafe", "fast_food", "bar", "ice_cream"): return "gastronomia"
        if v == "police": return "policia"
        if v == "townhall": return "gobierno"
        if v in ("bus_station", "ferry_terminal"): return "transporte"
        if v == "fuel": return "combustible"
        if v == "place_of_worship": return "iglesias"
    if k == "tourism" and v in ("hotel", "hostel", "guest_house", "motel", "apartment"): return "alojamiento"
    if k == "leisure" and v in ("park", "nature_reserve"): return "parques"
    if k == "shop" and v in ("mall", "department_store"): return "compras"
    if k == "healthcare": return "salud"
    if k == "shop" and v in ("supermarket", "convenience", "greengrocer", "butcher", "bakery"): return "supermercados"
    if k == "office" and v == "government": return "gobierno"
    if k == "office" and v == "notary": return "escribanias"   # этап 6: escribanías — нужны иммигрантам
    return "other"

OV = {
    "escuelas": {"school", "elementary_school", "high_school", "preschool", "public_school", "private_school", "middle_school", "college_university"},
    "salud": {"hospital", "doctors_office", "dental_clinic", "medical_center", "health_care", "pediatric_clinic", "clinic",
              "laboratory_testing", "diagnostic_imaging", "medical_laboratory"},
    "farmacias": {"pharmacy"}, "bancos": {"bank", "bank_or_credit_union", "atm", "currency_exchange"},
    "supermercados": {"grocery_store", "supermarket", "convenience_store"},
    "gastronomia": {"restaurant", "cafe", "coffee_shop", "fast_food_restaurant", "pizza_restaurant", "burger_restaurant", "bar"},
    "policia": {"police_station"}, "gobierno": {"government_office", "town_hall"}, "transporte": {"bus_station"},
    "alojamiento": {"hotel", "lodging", "motel", "hostel", "bed_and_breakfast", "guest_house", "resort"},
    "combustible": {"gas_station"}, "iglesias": {"christian_place_of_worship", "church_cathedral", "place_of_worship"},
    "compras": {"shopping_mall", "department_store"}, "parques": {"park", "plaza"},
    "escribanias": {"notary_public"},
}
OV_THRESH = {"farmacias": 0.5, "bancos": 0.5, "salud": 0.5, "escuelas": 0.5}

def ov_rubric(cat):
    for r, s in OV.items():
        if cat in s:
            return r
    return "other"

def inside(gdf):
    t = gpd.read_parquet(B("ine", "territorios.parquet"), columns=["level", "code", "geometry"])
    deps = t[t.level == "departamento"][["geometry"]]
    j = gpd.sjoin(gdf, deps, predicate="within", how="inner")
    return j[~j.index.duplicated()].drop(columns=["index_right"])

def poi_sources():
    out = {}
    ine = gpd.read_parquet(B("ine", "ine_poi.parquet"))
    ine = ine[ine.rubric.isin(INE_RUB)].copy()
    ine["rubric_map"] = ine.rubric.map(INE_RUB)
    # В слоях INE в поле name — название (школы) или место (медпункты, полиция), а вид учреждения — в поле type.
    # Полное название = вид + название: «Escuela Basica Nro 660 San Francisco y San Blas», «Hospital Regional Encarnacion».
    def compose(n, t, r):
        n = n if isinstance(n, str) else ""
        t = t if isinstance(t, str) else ""
        if r == "municipalidad":
            return f"{n} — {t}" if n and t and t.upper() not in n.upper() else (n or t)
        if r in ("educacion", "salud_publica", "policia") and t and not n.upper().startswith(t.upper()):
            return f"{t} {n}".strip()
        return n
    ine["name"] = [compose(n, t, r) for n, t, r in zip(ine["name"], ine["type"], ine.rubric)]
    # у площадей и парков INE в названии нет слова «Plaza»/«Parque» — оно в поле типа; без названия — не объект
    pl = ine.rubric == "plaza_parque"
    ine.loc[pl & ine["name"].isna(), "name"] = ""
    ine.loc[pl & (ine["name"] != ""), "name"] = [t.title() + " " + n if isinstance(t, str) and not n.upper().startswith(t.upper()) else n
                                                 for t, n in zip(ine.loc[pl & (ine["name"] != ""), "type"], ine.loc[pl & (ine["name"] != ""), "name"])]
    ine = ine.reset_index(drop=True)
    out["poi_ine"] = pd.DataFrame({"id": "ine:" + ine.index.astype(str), "rubric": ine.rubric_map, "name": ine["name"].fillna(""),
                                   "type": ine["type"].fillna(""), "lon": ine.geometry.x, "lat": ine.geometry.y})

    osm = gpd.read_parquet(B("osm", "osm_poi.parquet"))
    osm = inside(osm)
    osm["rubric"] = [osm_rubric(k, v) for k, v in zip(osm.key, osm.value)]
    osm = osm[(osm.rubric != "other") | osm.name.notna()]
    osm = osm[~((osm.key == "highway") | (osm.key == "public_transport") | osm.value.isin(["parking", "parking_space", "bench", "waste_basket", "shelter"]))]
    out["poi_osm"] = pd.DataFrame({"id": "osm:" + osm.osm_type + osm.osm_id.astype(str), "rubric": osm.rubric, "name": osm.name.fillna(""),
                                   "type": osm.value, "lon": osm.geometry.x, "lat": osm.geometry.y})

    ov = gpd.read_parquet(B("overture", "overture_places.parquet"))
    ov = inside(ov)
    ov["rubric"] = ov.category.fillna("").map(ov_rubric)
    th = ov.rubric.map(OV_THRESH).fillna(0.7)
    ov = ov[(ov.confidence >= th) & ov.name.notna() & (ov.operating_status.fillna("open") == "open")]
    out["poi_ov"] = pd.DataFrame({"id": "ov:" + ov.overture_id, "rubric": ov.rubric, "name": ov.name,
                                  "type": ov.category.fillna(""), "lon": ov.lon, "lat": ov.lat})
    # Рубрика «Торговые центры» (решение 08.10.2026): только если в названии shopping / centro comercial / galería / mall
    # или в OSM shop=mall. Остальное, что источники пометили торговым центром (лавки, магазины), — в «other».
    import re as _re
    MALL = _re.compile(r"shopping|centro\s+comercial|galer[ií]a|\bmall\b", _re.I)
    for k in out:
        df = out[k]
        bad = (df.rubric == "compras") & ~df["name"].fillna("").str.contains(MALL)
        if k == "poi_osm":
            bad &= df["type"] != "mall"
        out[k].loc[bad, "rubric"] = "other"
    # Escribanías (этап 6): в OSM и Overture часть нотариусов помечена как office=lawyer / lawyer и т. п. —
    # берём только тех, у кого в названии «escribanía»/«escribano(a)».
    ESC = _re.compile(r"escriban", _re.I)
    for k in ("poi_osm", "poi_ov"):
        df = out[k]
        out[k].loc[(df.rubric == "other") & df["name"].fillna("").str.contains(ESC), "rubric"] = "escribanias"
    for k in out:  # пустые геометрии (есть в слоях INE) не годятся ни для карты, ни для поиска
        out[k] = out[k][out[k].lon.notna() & out[k].lat.notna()].reset_index(drop=True)
    return out

if __name__ == "__main__":
    for k, v in poi_sources().items():
        print(k, len(v), v.rubric.value_counts().to_dict())
