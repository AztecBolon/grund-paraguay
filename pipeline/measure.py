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
        if "confidence" in ov:
            res["overture_conf_gt_0_7_by_zone"] = ov[ov.confidence > 0.7].zone.value_counts().to_dict()

    json.dump(res, open(os.path.join(OUT, "measure.json"), "w"), ensure_ascii=False, indent=1, default=lambda x: int(x) if hasattr(x, "__int__") else str(x))
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str)[:6000])

if __name__ == "__main__":
    main()
