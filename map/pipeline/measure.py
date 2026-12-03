#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Замеры по зонам A–F (закрывает открытые вопросы 5–6 исследования) → data/build/measure/*.json|csv.

Зона точки = зона барио INE, в который она попадает; точки вне Парагвая — «outside».
"""
import os, json, re, unicodedata
import pandas as pd
import geopandas as gpd
from rapidfuzz import fuzz

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = lambda *p: os.path.join(ROOT, "data", "build", *p)
OUT = B("measure"); os.makedirs(OUT, exist_ok=True)

RUBRICS_OSM = {
    "escuelas":      lambda d: (d.key == "amenity") & d.value.isin(["school", "kindergarten", "college", "university"]),
    "salud":         lambda d: ((d.key == "amenity") & d.value.isin(["hospital", "clinic", "doctors", "dentist"])) | (d.key == "healthcare"),
    "farmacias":     lambda d: (d.key == "amenity") & (d.value == "pharmacy"),
    "bancos":        lambda d: (d.key == "amenity") & (d.value == "bank"),
    "cajeros":       lambda d: (d.key == "amenity") & (d.value == "atm"),
    "supermercados": lambda d: (d.key == "shop") & d.value.isin(["supermarket", "convenience"]),
    "gastronomia":   lambda d: (d.key == "amenity") & d.value.isin(["cafe", "restaurant", "fast_food"]),
    "policia":       lambda d: (d.key == "amenity") & (d.value == "police"),
    "gobierno":      lambda d: ((d.key == "office") & (d.value == "government")) | ((d.key == "amenity") & (d.value == "townhall")),
    "paradas_bus":   lambda d: (d.value == "bus_stop") | ((d.key == "public_transport") & (d.value == "platform") & (d.bus == "yes")),
}
RUBRICS_INE = {"escuelas": "educacion", "salud": "salud_publica", "policia": "policia", "gobierno": "municipalidad"}
ZONES = ["A", "B", "C", "D", "E", "F"]
OV_RUBRICS = {  # Overture taxonomy.primary (релиз 2026-09-23.1)
    "escuelas": lambda c, b: c.isin(["school", "elementary_school", "high_school", "preschool", "public_school", "private_school", "middle_school", "college_university"]),
    "salud": lambda c, b: c.isin(["hospital", "doctors_office", "dental_clinic", "medical_center", "health_care", "pediatric_clinic", "clinic"]) | b.eq("hospital"),
    "farmacias": lambda c, b: c.isin(["pharmacy"]),
    "bancos": lambda c, b: c.isin(["bank", "bank_or_credit_union"]),
    "cajeros": lambda c, b: c.isin(["atm"]),
    "supermercados": lambda c, b: c.isin(["grocery_store", "supermarket", "convenience_store"]),
    "gastronomia": lambda c, b: b.isin(["restaurant", "casual_eatery", "cafe", "coffee_shop"]) | c.isin(["restaurant", "cafe", "coffee_shop", "fast_food_restaurant"]),
    "policia": lambda c, b: c.isin(["police_station"]),
    "gobierno": lambda c, b: c.isin(["government_office", "town_hall"]),
    "paradas_bus": lambda c, b: c.isin(["bus_station", "bus_stop"]),
}

def norm(s):
    if not isinstance(s, str):
        return ""
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"\b(escuela|colegio|esc|col|basica|n[°ºo]?|nro|numero|centro|educativo|unidad|de|del|la|el|los|las|salud|puesto|hospital|regional|distrital|usf|comisaria|sub|subcomisaria|municipalidad)\b", " ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()

def with_zone(g, barrios):
    j = gpd.sjoin(g.to_crs(4326), barrios[["zone", "code", "geometry"]].rename(columns={"code": "barrio_code"}),
                  how="left", predicate="within")
    j = j[~j.index.duplicated()]
    j["zone"] = j["zone"].fillna("outside")
    return j.drop(columns=["index_right"])

def main():
    terr = gpd.read_parquet(B("ine", "territorios.parquet"))
    barrios = terr[terr.level == "barrio_localidad"].copy()
    pop = barrios.groupby("zone")["population_2022"].sum().to_dict()
    res = {"population_2022_by_zone": pop, "barrios_by_zone": barrios.zone.value_counts().to_dict()}

    osm = with_zone(gpd.read_parquet(B("osm", "osm_poi.parquet")), barrios)
    ine = gpd.read_parquet(B("ine", "ine_poi.parquet"))
    ine = with_zone(ine.drop(columns=["zone"]), barrios)
    ov_path = B("overture", "overture_places.parquet")
    ov = with_zone(gpd.read_parquet(ov_path), barrios) if os.path.exists(ov_path) else None

    rows = []
    for rub, f in RUBRICS_OSM.items():
        sub = osm[f(osm)]
        for z in ZONES + ["outside"]:
            r = {"rubric": rub, "zone": z, "osm": int((sub.zone == z).sum())}
            if rub in RUBRICS_INE:
                r["ine"] = int(((ine.rubric == RUBRICS_INE[rub]) & (ine.zone == z)).sum())
            rows.append(r)
    t = pd.DataFrame(rows)
    t.to_csv(os.path.join(OUT, "objects_by_rubric_zone.csv"), index=False)
    res["objects_by_rubric_zone"] = t.pivot_table(index="rubric", columns="zone", values="osm", aggfunc="sum").fillna(0).astype(int).to_dict()
    res["ine_by_rubric_zone"] = ine.pivot_table(index="rubric", columns="zone", values="name", aggfunc="count").fillna(0).astype(int).to_dict()
    res["osm_poi_total_by_zone"] = osm.zone.value_counts().to_dict()

    # номера домов и индексы
    addr = with_zone(gpd.read_parquet(B("osm", "osm_addr.parquet")), barrios)
    hn = addr[addr.housenumber.notna()]
    res["housenumbers_by_zone"] = hn.zone.value_counts().to_dict()
    res["housenumbers_per_1000_pop"] = {z: round(1000 * hn[hn.zone == z].shape[0] / pop[z], 2) for z in ZONES if pop.get(z)}
    res["osm_extract_outside_paraguay"] = {
        "poi": int((osm.zone == "outside").sum()), "poi_total": int(len(osm)),
        "housenumbers": int((hn.zone == "outside").sum()), "housenumbers_total": int(len(hn)),
        "postcodes": int(((addr.zone == "outside") & addr.postcode.notna()).sum()), "postcodes_total": int(addr.postcode.notna().sum())}
    pc = addr[addr.postcode.notna() & (addr.zone != "outside")]
    res["housenumbers_paraguay"] = {"total": int((hn.zone != "outside").sum()),
        "on_buildings": int(((hn.zone != "outside") & hn.is_building).sum()), "on_poi": int(((hn.zone != "outside") & hn.is_poi).sum())}
    top_barrios = pc.barrio_code.value_counts().head(10)
    names = dict(zip(barrios.code, barrios.name + " (" + barrios.district_name.fillna("") + ")"))
    res["postcode"] = {
        "total": int(len(pc)), "with_housenumber": int(pc.housenumber.notna().sum()),
        "length_distribution": pc.postcode.astype(str).str.len().value_counts().to_dict(),
        "by_zone": pc.zone.value_counts().to_dict(),
        "src_tag_top": pc.src_tag.fillna("(нет)").value_counts().head(8).to_dict() if "src_tag" in pc else None,
        "top_barrios": {names.get(k, k): int(v) for k, v in top_barrios.items()},
        "top_values": pc.postcode.astype(str).value_counts().head(10).to_dict(),
        "share_in_top10_barrios": round(top_barrios.sum() / len(pc), 3),
    }

    # улицы OSM: доля с названием (по длине), residential/living_street/tertiary+
    hw = with_zone(gpd.read_parquet(B("osm", "osm_highways.parquet")), barrios)
    streets = hw[hw.highway.isin(["residential", "living_street", "tertiary", "secondary", "primary", "unclassified"])]
    res["osm_streets_named_share_by_zone"] = {
        z: round(streets[(streets.zone == z) & streets.name.notna()].length_m.sum() / max(streets[streets.zone == z].length_m.sum(), 1), 3) for z in ZONES}
    res["osm_track_share_by_zone"] = {z: round(hw[(hw.zone == z) & (hw.highway == "track")].length_m.sum() / max(hw[hw.zone == z].length_m.sum(), 1), 3) for z in ZONES}
    vpath = B("ine", "ine_vias.parquet")
    if os.path.exists(vpath):
        v = gpd.read_parquet(vpath)
        vu = v[v.urban]
        res["ine_vias_named_share_by_zone"] = {
            z: round(v[(v.zone == z) & v.name.notna() & (v.name.astype(str).str.strip() != "")].length_m.sum() / max(v[v.zone == z].length_m.sum(), 1), 3) for z in ZONES}
        res["ine_vias_urban_named_share_by_zone"] = {
            z: round(vu[(vu.zone == z) & vu.name.notna() & (vu.name.astype(str).str.strip() != "")].length_m.sum() / max(vu[vu.zone == z].length_m.sum(), 1), 3) for z in ZONES}
        res["ine_vias_km_by_zone"] = {z: round(v[v.zone == z].length_m.sum() / 1000) for z in ZONES}

    # автобусные маршруты OSM
    bus = gpd.read_parquet(B("osm", "osm_bus_routes.parquet"))
    bus = with_zone(bus, barrios)
    res["bus_routes_by_zone"] = bus.zone.value_counts().to_dict()
    res["bus_routes_network_top"] = bus.network.fillna("(нет)").value_counts().head(8).to_dict()

    # пробная дедупликация INE ↔ OSM (школы, медицина, полиция): ближайший в радиусе R + сходство названий
    dd = {}
    o3857 = osm.to_crs(3857); i3857 = ine.to_crs(3857)
    for rub in ["escuelas", "salud", "policia"]:
        a = i3857[i3857.rubric == RUBRICS_INE[rub]].copy(); b = o3857[RUBRICS_OSM[rub](o3857)].copy()
        a["n"] = a.name.map(norm); b["n"] = b.name.map(norm)
        j = gpd.sjoin_nearest(a[["n", "zone", "geometry"]], b[["n", "geometry"]].rename(columns={"n": "n_osm"}),
                              how="left", max_distance=500, distance_col="dist")
        j = j[~j.index.duplicated()]
        j["sim"] = [fuzz.token_set_ratio(x, y) if isinstance(y, str) and x and y else 0 for x, y in zip(j.n, j.n_osm)]
        out = {"ine_total": int(len(a)), "osm_total": int(len(b))}
        for R in (50, 150, 300, 500):
            near = j.dist <= R
            out[f"near_{R}m"] = int(near.sum())
            out[f"near_{R}m_name80"] = int((near & (j.sim >= 80)).sum())
        out["by_zone_near150_name80"] = j[(j.dist <= 150) & (j.sim >= 80)].zone.value_counts().to_dict()
        dd[rub] = out
    res["dedup_ine_osm"] = dd

    if ov is not None:
        res["overture_by_zone"] = ov.zone.value_counts().to_dict()
        res["overture_by_zone_conf"] = {str(t): ov[ov.confidence > t].zone.value_counts().to_dict() for t in (0.5, 0.7, 0.9)}
        orow = []
        for rub, f in OV_RUBRICS.items():
            m = f(ov.category.fillna(""), ov.basic_category.fillna(""))
            for z in ZONES:
                orow.append({"rubric": rub, "zone": z, "overture_all": int((m & (ov.zone == z)).sum()),
                             "overture_conf_0_5": int((m & (ov.zone == z) & (ov.confidence > 0.5)).sum()),
                             "overture_conf_0_7": int((m & (ov.zone == z) & (ov.confidence > 0.7)).sum())})
        ot = pd.DataFrame(orow)
        t2 = t.merge(ot, on=["rubric", "zone"], how="left")
        t2.to_csv(os.path.join(OUT, "objects_by_rubric_zone.csv"), index=False)
        res["overture_rubric_zone_conf_0_5"] = ot.pivot_table(index="rubric", columns="zone", values="overture_conf_0_5").astype(int).to_dict()
        # калибровка порога: доля мест Overture, подтверждённых OSM (≤100 м, та же рубрика, название ≥70), по корзинам confidence
        o3857v = ov.to_crs(3857)
        cal = {}
        for rub in ["farmacias", "bancos", "escuelas", "gastronomia", "supermercados"]:
            a = o3857v[OV_RUBRICS[rub](o3857v.category.fillna(""), o3857v.basic_category.fillna("")) & (o3857v.zone != "outside")].copy()
            b = o3857[RUBRICS_OSM[rub](o3857) & (o3857.zone != "outside")].copy()
            a["n"] = a.name.map(norm); b["n"] = b.name.map(norm)
            j = gpd.sjoin_nearest(a[["n", "confidence", "geometry"]], b[["n", "geometry"]].rename(columns={"n": "n_osm"}), how="left", max_distance=100, distance_col="dist")
            j = j[~j.index.duplicated()]
            j["ok"] = [bool(isinstance(y, str) and x and y and fuzz.token_set_ratio(x, y) >= 70) for x, y in zip(j.n, j.n_osm)]
            j["bucket"] = pd.cut(j.confidence, [0, 0.3, 0.5, 0.7, 0.9, 1.0], include_lowest=True).astype(str)
            cal[rub] = {k: {"n": int(len(v)), "confirmed_by_osm": round(float(v.ok.mean()), 3)} for k, v in j.groupby("bucket")}
        res["overture_confidence_calibration"] = cal

    json.dump(res, open(os.path.join(OUT, "measure.json"), "w"), ensure_ascii=False, indent=1, default=lambda x: int(x) if hasattr(x, "__int__") else str(x))
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str)[:6000])

if __name__ == "__main__":
    main()
