#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Слои INE (data/raw/ine/<дата>/) → data/build/ine/.

  territorios.parquet  — единый справочник: departamento / distrito / barrio_localidad,
                         коды INE, родитель, зона качества A–F, население переписи 2022 (если есть)
  ine_poi.parquet      — школы, медучреждения, полиция, муниципалитеты, губернаторства, площади
  ine_vias.parquet     — улицы и дороги (если выгружены)
  ine_unidades.parquet — экономические единицы переписи (категория, без названий; если выгружены)
У каждой записи: source, license, source_date, fetched_at, zone.
"""
import glob, os, json, zipfile, re
import pandas as pd
import geopandas as gpd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LICENSE = "Decreto 4064/2015 (metadatos INE: public_domain); ver nota «uso exclusivo para fines estadísticos»"
SOURCE_DATES = {  # дата публикации / обновления слоя по метаданным GeoNode (проверено 05.10.2026)
    "departamentos": "2026-09-15", "distritos": "2026-07-15", "barrios_localidades": "2026-03-23",
    "censo2022_barloc": "2026-03-25", "censo2022_distritos": "2026-08-13", "locales_educativos": "2025-08-01",
    "puestos_salud_publicos": "2026-02-05", "puestos_policiales": "2025-08-01", "municipalidades": "2023-12-14",
    "gobernaciones": "2023-12-15", "plazas_parques": "2023-12-14", "unidades_economicas": "2026-02-25",
    "vias": "2023-11-06",
}

# --- Зоны качества (issledovanie §2). Состав Gran Asunción — рабочее определение, на согласование.
GRAN_ASUNCION = {"0000"} | {"11" + d for d in []}
GRAN_ASUNCION_NAMES = {"ASUNCION", "FERNANDO DE LA MORA", "LAMBARE", "LUQUE", "MARIANO ROQUE ALONSO", "ÑEMBY",
                       "NEMBY", "SAN ANTONIO", "SAN LORENZO", "VILLA ELISA", "CAPIATA", "LIMPIO", "AREGUA",
                       "ITAUGUA", "J. AUGUSTO SALDIVAR", "J.AUGUSTO SALDIVAR", "JULIAN AUGUSTO SALDIVAR", "YPANE"}
CHACO_DPTOS = {"15", "16", "17"}
# Перепись 2022 (Diccionario_de_Variables.xlsx): pob1 всего, pob2 мужчины, pob3 женщины, pob4 0–14, pob5 15–64,
# pob6 65+, pob7 медианный возраст; viv1 всего жилищ, viv2 частных занятых, viv4 с электричеством, viv48 с интернетом
CENSUS_FIELDS = ["pob1", "pob2", "pob3", "pob4", "pob5", "pob6", "pob7", "viv1", "viv2", "viv4", "viv48"]

def strip_accents(s):
    import unicodedata
    if s is None:
        return ""
    s = unicodedata.normalize("NFD", str(s))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn" or c == "̃")
    return re.sub(r"\s+", " ", s.replace("̃", "")).strip().upper()

def fix_text(s):
    """Часть записей INE содержит двойную кодировку (напр. «PEÃ‘A» вместо «PEÑA»)."""
    if not isinstance(s, str) or "Ã" not in s:
        return s
    try:
        return s.encode("cp1252").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s.replace("Ã‘", "Ñ").replace("Ã±", "ñ")

def zone_for(dpto, dist_name, urban):
    if dpto == "00" or (dpto == "11" and strip_accents(dist_name) in GRAN_ASUNCION_NAMES):
        return "A"
    if dpto == "07":
        return "B"
    if dpto == "10":
        return "C"
    if dpto in CHACO_DPTOS:
        return "F"
    return "D" if urban else "E"

def latest_dir():
    ds = sorted(glob.glob(os.path.join(ROOT, "data", "raw", "ine", "*")))
    return ds[-1]

def read_layer(d, key):
    for ext in ("zip", "geojson"):
        p = os.path.join(d, f"py-ine-{key}-{os.path.basename(d)}.{ext}")
        if os.path.exists(p):
            g = gpd.read_file(f"zip://{p}", encoding="utf-8") if ext == "zip" else gpd.read_file(p)
            if g.crs is None:
                g = g.set_crs("EPSG:4326")
            return g.to_crs("EPSG:4326")
    return None

def cols_lower(g):
    g.columns = [c if c == "geometry" else c.lower() for c in g.columns]
    return g

def meta(df, key, fetched):
    df["source"] = f"INE Paraguay — {key}"
    df["license"] = LICENSE
    df["source_date"] = SOURCE_DATES.get(key)
    df["fetched_at"] = fetched
    return df

def main():
    d = latest_dir(); fetched = os.path.basename(d)
    out = os.path.join(ROOT, "data", "build", "ine"); os.makedirs(out, exist_ok=True)
    rep = {}

    dep = cols_lower(read_layer(d, "departamentos"))
    dis = cols_lower(read_layer(d, "distritos"))
    bar = cols_lower(read_layer(d, "barrios_localidades"))
    cen = read_layer(d, "censo2022_barloc")
    cen_d = read_layer(d, "censo2022_distritos")

    dep_rows = gpd.GeoDataFrame({
        "level": "departamento", "code": dep["dpto"], "parent_code": None, "name": dep["dpto_desc"],
        "dpto": dep["dpto"], "urban": None}, geometry=dep.geometry, crs="EPSG:4326")
    dis_rows = gpd.GeoDataFrame({
        "level": "distrito", "code": dis["clave"], "parent_code": dis["dpto"], "name": dis["dist_desc_"],
        "dpto": dis["dpto"], "urban": None}, geometry=dis.geometry, crs="EPSG:4326")
    bar_rows = gpd.GeoDataFrame({
        "level": "barrio_localidad", "code": bar["clave_bar"], "name": bar["barlo_desc"],
        # у 2 записей Encarnación поле CLAVE пустое — восстанавливаем из DPTO+DISTRITO
        "parent_code": bar["clave"].fillna(bar["dpto"].astype(str) + bar["distrito"].astype(str)),
        "dpto": bar["dpto"], "urban": bar["area"].astype(str).eq("1")}, geometry=bar.geometry, crs="EPSG:4326")
    dist_name = dict(zip(dis["clave"], dis["dist_desc_"]))
    bar_rows["district_name"] = bar_rows["parent_code"].map(dist_name)
    dis_rows["district_name"] = dis_rows["name"]
    dep_rows["district_name"] = None

    # население: перепись 2022 по барио (код: dpto+dist+barloc без признака area) — поле pob1
    if cen is not None:
        c = cols_lower(cen)
        key = c["cod_dep"].astype(str).str.zfill(2) + c["cod_dis"].astype(str).str.zfill(2) + c["cod_bar_lo"].astype(str).str.zfill(3)
        pop = dict(zip(key, c.get("pob1")))
        bk = bar["dpto"].astype(str) + bar["distrito"].astype(str) + bar["bar_loc"].astype(str)
        bar_rows["population_2022"] = bk.map(pop).values
        for f in CENSUS_FIELDS:
            if f in c.columns:
                bar_rows["c_" + f] = bk.map(dict(zip(key, c[f]))).values
        rep["censo_barloc_matched"] = int(bar_rows["population_2022"].notna().sum())
    if cen_d is not None:
        c = cols_lower(cen_d)
        key = c["cod_dep"].astype(str).str.zfill(2) + c["cod_dis"].astype(str).str.zfill(2)
        dis_rows["population_2022"] = dis_rows["code"].map(dict(zip(key, c["pob1"])))
        for f in CENSUS_FIELDS + ["justificac"]:
            if f in c.columns:
                dis_rows["c_" + f] = dis_rows["code"].map(dict(zip(key, c[f])))

    terr = pd.concat([dep_rows, dis_rows, bar_rows], ignore_index=True)
    terr["zone"] = [None if lvl == "departamento" else zone_for(dp, dn, u if u is not None else True)
                    for lvl, dp, dn, u in zip(terr["level"], terr["dpto"], terr["district_name"], terr["urban"])]
    # для дистриктов зона по названию/департаменту; «D/E» у дистрикта не различаем → D
    rep["fixed_encoding_territorios"] = int(terr["name"].astype(str).str.contains("Ã").sum())
    terr["name"] = terr["name"].map(fix_text)
    terr = gpd.GeoDataFrame(terr, geometry="geometry", crs="EPSG:4326")
    terr["source"] = terr["level"].map({"departamento": "INE — departamentos_ine_2022",
                                        "distrito": "INE — Distritos_Paraguay_INE_2022_conID",
                                        "barrio_localidad": "INE — BARLOC_2025"})
    terr["license"] = LICENSE
    terr["source_date"] = terr["level"].map({"departamento": SOURCE_DATES["departamentos"],
                                             "distrito": SOURCE_DATES["distritos"],
                                             "barrio_localidad": SOURCE_DATES["barrios_localidades"]})
    terr["fetched_at"] = fetched
    terr.to_parquet(os.path.join(out, "territorios.parquet"))
    rep["territorios"] = terr["level"].value_counts().to_dict()

    # POI INE
    pois = []
    spec = {"locales_educativos": "educacion", "puestos_salud_publicos": "salud_publica",
            "puestos_policiales": "policia", "municipalidades": "municipalidad",
            "gobernaciones": "gobernacion", "plazas_parques": "plaza_parque"}
    for key, rub in spec.items():
        g = read_layer(d, key)
        if g is None:
            continue
        g = cols_lower(g)
        col = lambda n: g[n] if n in g.columns else pd.Series([None] * len(g), index=g.index)
        pts = g.geometry if (g.geom_type == "Point").all() else g.geometry.representative_point()
        dp = col("dpto").astype(str).str.zfill(2)
        ar = col("area").astype(str)
        has_bl = "barloc" in g.columns
        df = gpd.GeoDataFrame({
            "rubric": rub, "name": col("nombref"), "type": col("descref"), "sector": col("desccodref"),
            "category": col("desc_categ") if "desc_categ" in g.columns else col("desc_class"),
            "dpto": dp, "district_name": col("distdesc"),
            "barloc_code": (dp + col("distrito").astype(str).str.zfill(2) + ar + col("barloc").astype(str).str.zfill(3)) if has_bl else None,
            "urban": ar.eq("1") if "area" in g.columns else True,
        }, geometry=pts, crs="EPSG:4326")
        df["zone"] = [zone_for(a, b, c) for a, b, c in zip(df["dpto"], df["district_name"], df["urban"])]
        rep[f"fixed_encoding_{key}"] = int(df["name"].astype(str).str.contains("Ã").sum())
        df["name"] = df["name"].map(fix_text)
        pois.append(meta(df, key, fetched))
        rep[f"poi_{key}"] = len(df)
    if pois:
        gpd.GeoDataFrame(pd.concat(pois, ignore_index=True), crs="EPSG:4326").to_parquet(os.path.join(out, "ine_poi.parquet"))

    vparts = sorted(glob.glob(os.path.join(d, "py-ine-vias-*.zip")))  # выгружается по департаментам
    v = pd.concat([gpd.read_file(f"zip://{p}", encoding="utf-8") for p in vparts], ignore_index=True) if vparts else None
    if v is not None:
        v = gpd.GeoDataFrame(v, geometry="geometry", crs="EPSG:4326")
        rep["vias_files"] = len(vparts)
        v = cols_lower(v)
        df = gpd.GeoDataFrame({
            "name": v.get("nombre").map(fix_text), "type": v.get("destipovia"), "surface": v.get("desrodavia"),
            "length_m": v.get("long_metro"), "dpto": v.get("dpto").astype(str), "district_name": v.get("dist_desc"),
            "urban": v.get("area").astype(str).eq("1")}, geometry=v.geometry, crs="EPSG:4326")
        df["zone"] = [zone_for(a, b, c) for a, b, c in zip(df["dpto"], df["district_name"], df["urban"])]
        meta(df, "vias", fetched).to_parquet(os.path.join(out, "ine_vias.parquet"))
        rep["vias"] = len(df)

    uparts = sorted(glob.glob(os.path.join(d, "py-ine-unidades_economicas-*.zip")))  # по департаментам
    u = pd.concat([gpd.read_file(f"zip://{p}", encoding="utf-8") for p in uparts], ignore_index=True) if uparts else None
    if u is not None:
        u = gpd.GeoDataFrame(u, geometry="geometry", crs="EPSG:4326")
        u = cols_lower(u)
        df = gpd.GeoDataFrame({
            "category": u.get("desccodref"), "type": u.get("descref"), "dpto": u.get("dpto").astype(str),
            "district_name": u.get("distdesc"), "urban": u.get("area").astype(str).eq("1")}, geometry=u.geometry, crs="EPSG:4326")
        df["zone"] = [zone_for(a, b, c) for a, b, c in zip(df["dpto"], df["district_name"], df["urban"])]
        meta(df, "unidades_economicas", fetched).to_parquet(os.path.join(out, "ine_unidades.parquet"))
        rep["unidades_economicas"] = len(df)

    json.dump(rep, open(os.path.join(out, "_report.json"), "w"), ensure_ascii=False, indent=2, default=str)
    print(json.dumps(rep, ensure_ascii=False, default=str))

if __name__ == "__main__":
    main()
