#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Открытые данные справочника — то, что производно от OpenStreetMap, публикуется под ODbL 1.0
(решение этапа 0, п. 5; требование ODbL, ст. 4.4 и 4.6).

  python3 tools/export_opendata.py  →  site/datos-abiertos/paraguay-map-osm-derivados-<дата>.zip

Что в архиве (GeoJSON, WGS84):
  calles.geojson          улицы 16 городов: сведённые названия INE и OSM, линия, источники, барио
  lugares.geojson         объекты 16 городов: название, рубрика, точка, ВСЕ исходные идентификаторы
                          (osm:…, ov:…, ine:…) — таблица соответствий источников
  lineas-omnibus.geojson  автобусные линии OSM с остановками (route=bus)
  numeros-casa.geojson    номера домов OSM, использованные на страницах улиц
  LEEME.txt / README.txt  лицензия, атрибуция, дата, как получено
Тайлы карты (Produced Work) собираются из выгрузки OSM по правилам pipeline/build_tiles.py — метод
изменения базы опубликован вместе с кодом (ODbL 4.6 b): в архив кладётся копия скриптов пайплайна.
INE (Decreto 4064/2015) и Overture (CDLA-Permissive 2.0) в этих файлах — с атрибуцией по своим условиям.
"""
import gzip, json, glob, os, zipfile, datetime
import geopandas as gpd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "site", "build-scripts", "data")
OUT = os.path.join(ROOT, "site", "datos-abiertos")
OSM_DATE = "2026-10-03"

def fc(features):
    return {"type": "FeatureCollection", "features": features}

def main():
    os.makedirs(OUT, exist_ok=True)
    calles, lugares = [], []
    for f in sorted(glob.glob(os.path.join(DATA, "ciudad-*.json.gz"))):
        city = os.path.basename(f)[7:-8]
        d = json.load(gzip.open(f, "rt", encoding="utf-8"))
        for s in d["streets"]:
            calles.append({"type": "Feature", "geometry": {"type": "MultiLineString", "coordinates": s["coords"]},
                           "properties": {"ciudad": city, "id": f"{city}:{s['id']}", "nombre": s["name"],
                                          "nombres_ine": s["ine_names"], "nombres_osm": s["osm_names"],
                                          "fuentes": s["src"], "barrios_ine": s["barrios"], "largo_m": s.get("len_m")}})
        for o in d["objects"]:
            lugares.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [o["lon"], o["lat"]]},
                            "properties": {"ciudad": city, "id": f"{city}:{o['id']}", "nombre": o["name"], "rubro": o["rubric"],
                                           "barrio_ine": o.get("barrio"),
                                           "registros": [{"fuente": s["src"], "id": s["id"], "nombre": s["name"], "tipo": s.get("type")} for s in o["sources"]]}})
    lines = gpd.read_parquet(os.path.join(ROOT, "data", "build", "osm", "osm_bus_lines.parquet"))
    lines = lines[["osm_id", "ref", "name", "operator", "stops", "geometry"]]
    addr = gpd.read_parquet(os.path.join(ROOT, "data", "build", "osm", "osm_addr.parquet"))
    # только номера домов в границах 16 городов (как на страницах улиц)
    t = gpd.read_parquet(os.path.join(ROOT, "data", "build", "ine", "territorios.parquet"), columns=["level", "code", "geometry"])
    codes = set()
    for f in glob.glob(os.path.join(DATA, "ciudad-*.json.gz")):
        codes |= set(json.load(gzip.open(f, "rt", encoding="utf-8"))["meta"]["districts"])
    area = t[t.code.isin(codes)].union_all() if hasattr(t, "union_all") else t[t.code.isin(codes)].unary_union
    addr = addr[addr.within(area)][["osm_type", "osm_id", "housenumber", "street", "postcode", "city", "geometry"]]
    stamp = datetime.date.today().isoformat()
    name = f"paraguay-map-osm-derivados-{stamp}.zip"
    readme_es = f"""Paraguay Map — datos derivados de OpenStreetMap
Fecha de generación: {stamp}. Datos de OpenStreetMap al {OSM_DATE} (extracto Geofabrik).

LICENCIA: Open Database License (ODbL) 1.0 — https://opendatacommons.org/licenses/odbl/1-0/
© OpenStreetMap contributors — https://www.openstreetmap.org/copyright
Estos archivos combinan datos de OpenStreetMap con datos del INE Paraguay (Decreto 4064/2015, art. 38;
fuente: INE, sin carácter oficial) y de Overture Maps Foundation (CDLA-Permissive 2.0). La base resultante
se publica bajo ODbL 1.0, como exige la licencia de OpenStreetMap.

ARCHIVOS
- calles.geojson: calles de 16 ciudades (Encarnación y Gran Asunción). Nombres según INE («Vías Paraguay 2022») y OSM, fuentes, barrios del INE.
- lugares.geojson: lugares por categoría con TODOS los registros de origen (ids osm:/ov:/ine:) — tabla de correspondencia entre fuentes.
- lineas-omnibus.geojson: líneas de ómnibus de OSM (relaciones route=bus) con ids de paradas.
- numeros-casa.geojson: números de casa de OSM dentro de las 16 ciudades.
- metodo/: scripts con los que se generaron estos datos y las teselas del mapa (método de alteración, ODbL 4.6 b).

Sitio: https://map.grandparaguay.com — no es un sitio oficial.
"""
    readme_ru = f"""Paraguay Map — данные, производные от OpenStreetMap
Собрано {stamp}. Данные OpenStreetMap на {OSM_DATE} (выгрузка Geofabrik).

ЛИЦЕНЗИЯ: Open Database License (ODbL) 1.0. © OpenStreetMap contributors.
Файлы объединяют OSM с данными INE Paraguay (Декрет 4064/2015, ст. 38) и Overture Maps (CDLA-Permissive 2.0);
итоговая база публикуется под ODbL 1.0, как требует лицензия OSM. Состав — см. LEEME.txt.
"""
    with zipfile.ZipFile(os.path.join(OUT, name), "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("LEEME.txt", readme_es)
        z.writestr("README.txt", readme_ru)
        z.writestr("calles.geojson", json.dumps(fc(calles), ensure_ascii=False))
        z.writestr("lugares.geojson", json.dumps(fc(lugares), ensure_ascii=False))
        z.writestr("lineas-omnibus.geojson", lines.to_json(ensure_ascii=False))
        z.writestr("numeros-casa.geojson", addr.to_json(ensure_ascii=False))
        for p in sorted(glob.glob(os.path.join(ROOT, "pipeline", "*.py"))) + [os.path.join(ROOT, "tools", "export_opendata.py")]:
            z.write(p, "metodo/" + os.path.basename(p))
    meta = {"file": name, "date": stamp, "osm_date": OSM_DATE, "bytes": os.path.getsize(os.path.join(OUT, name)),
            "counts": {"calles": len(calles), "lugares": len(lugares), "lineas": len(lines), "numeros_casa": len(addr)}}
    for old in glob.glob(os.path.join(OUT, "paraguay-map-osm-derivados-*.zip")):
        if os.path.basename(old) != name:
            os.remove(old)
    json.dump(meta, open(os.path.join(DATA, "datos-abiertos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(meta)

if __name__ == "__main__":
    main()
