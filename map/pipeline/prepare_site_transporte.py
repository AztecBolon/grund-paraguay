#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Раздел «Транспорт»: данные для сайта и карты → site/build-scripts/data/transporte.json.

Вход: data/build/transport/osm_transport.json (extract_transport.py), data/curation/transporte.json (посты DNM),
районы INE (data/raw/py-ine-distritos-*.zip — для привязки к дистрикту и отсечения объектов вне Парагвая).
Нужны только pyshp и shapely (pip install pyshp shapely).

Правила (решение 21.10.2026):
  frontera   — все 45 постов DNM; точка по таблице points курации (osm / approx / нет).
  aeropuerto — aeroway=aerodrome в Парагвае. Классы: intl — пост DNM «Aéreo» с режимом 24 ч;
               control — пост DNM «Aéreo» «según requerimiento»; codigo — есть код IATA или ICAO; otros — прочие
               (взлётки эстансий и т.п.: только на карте и в общем списке, без своей страницы).
  terminal   — amenity=bus_station в Парагвае, название с «terminal / estación de buses», без «línea / parada»
               (остановки и базы городских линий отсеиваются); дубли ≤ 400 м — один объект.
  balsa      — именованные линии route=ferry с концом в Парагвае (точка — парагвайский конец) и именованные
               ferry_terminal в Парагвае, не стоящие у такой линии; связь с постом DNM, если пост ≤ 3 км.
  tren       — станции с пассажирским сообщением: в 2026 году это только Энкарнасьон (поезд в Посадас).
"""
import glob, io, json, math, os, re, unicodedata, zipfile
import shapefile
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OSM = os.path.join(ROOT, "data", "build", "transport", "osm_transport.json")
CUR = os.path.join(ROOT, "data", "curation", "transporte.json")
OUT = os.path.join(ROOT, "site", "build-scripts", "data", "transporte.json")

TERM_YES = re.compile(r"terminal|estaci[oó]n de (?:buses|[oó]mnibus)|rodovi", re.I)
TERM_NO = re.compile(r"l[ií]nea|parada|predio|plataforma|ala (?:este|oeste)|metrob[uú]s", re.I)   # Metrobús — городской BRT, не междугородний
TAGS = ["iata", "icao", "operator", "phone", "website", "opening_hours", "addr:street", "addr:city", "wikidata", "alt_name", "official_name"]
TREN_STATIONS = {"osm:n9106387765"}   # Encarnación — поезд Энкарнасьон — Посадас (пост DNM «Tren Encarnación – Posadas»)

def dist_km(a, b, c, d):
    k = math.pi / 180
    return math.hypot((c - a) * k * math.cos((b + d) / 2 * k), (d - b) * k) * 6371

def slugify(s):
    s = unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:70].rstrip("-")

class Districts:
    def __init__(self):
        z = sorted(glob.glob(os.path.join(ROOT, "data", "raw", "py-ine-distritos-*.zip")) +
                   glob.glob(os.path.join(ROOT, "data", "raw", "ine", "*", "py-ine-distritos-*.zip")))[-1]
        zf = zipfile.ZipFile(z)
        b = [n[:-4] for n in zf.namelist() if n.endswith(".shp")][0]
        r = shapefile.Reader(shp=io.BytesIO(zf.read(b + ".shp")), dbf=io.BytesIO(zf.read(b + ".dbf")),
                             shx=io.BytesIO(zf.read(b + ".shx")), encoding="utf-8")
        self.geoms, self.codes = [], []
        for sr in r.iterShapeRecords():
            self.geoms.append(shape(sr.shape.__geo_interface__).buffer(0))
            self.codes.append(sr.record["CLAVE"])
        self.tree = STRtree(self.geoms)

    def code(self, lon, lat, tol_km=0.0):
        """Код дистрикта INE; tol_km — допуск для точек на берегу (пристани, мосты): ближайший дистрикт не дальше tol_km."""
        p = Point(lon, lat)
        for i in self.tree.query(p):
            if self.geoms[i].contains(p):
                return self.codes[i]
        if tol_km:
            i = self.tree.nearest(p)
            if self.geoms[i].distance(p) * 111 <= tol_km:
                return self.codes[i]
        return None

def main():
    O = json.load(open(OSM, encoding="utf-8"))
    C = json.load(open(CUR, encoding="utf-8"))
    D = Districts()
    by_id = {o["id"]: o for o in O["objects"]}
    places = {p["id"]: p for p in O["places"]}
    items = []

    def tags(o):
        return {k: o["tags"][k] for k in TAGS if k in o["tags"]}

    # ---------- посты DNM
    posts = []
    for f in C["fronteras"]:
        x = dict(f, kind="frontera", src=f.get("src", ["dnm_puestos"]))
        pt = C["points"].get(f["id"])
        if pt:
            loc, oid = pt
            o = by_id.get(oid) or places.get(oid)
            assert o, f"{f['id']}: нет {oid} в выгрузке OSM"
            x.update(lon=o["lon"], lat=o["lat"], loc=loc, osm=oid,
                     osm_name=(o.get("tags", {}).get("name") if "tags" in o else o.get("name")))
            x["dist"] = D.code(o["lon"], o["lat"], tol_km=3)
        else:
            x["loc"] = None
        posts.append(x)
    items += posts
    post_osm = {p["osm"]: p for p in posts if p.get("loc") == "osm"}

    # ---------- аэропорты
    seen = []
    for o in O["objects"]:
        if o["kind"] != "aeropuerto":
            continue
        t = o["tags"]; name = t.get("name") or t.get("name:es")
        dc = D.code(o["lon"], o["lat"])
        if not dc or not name:
            continue
        if any(s["name"] == name and dist_km(s["lon"], s["lat"], o["lon"], o["lat"]) < 3 for s in seen):
            continue
        post = post_osm.get(o["id"])
        if post:
            cls = "intl" if any("24 Horas" in h for h in post["hours"]) else "control"
        elif t.get("iata") or t.get("icao"):
            cls = "codigo"
        else:
            cls = "otros"
        x = {"id": "aero-" + slugify(name), "kind": "aeropuerto", "cls": cls, "name": name, "lon": o["lon"], "lat": o["lat"],
             "loc": "osm", "osm": o["id"], "dist": dc, "tags": tags(o), "src": ["osm"]}
        if post:
            x["dnm"] = post["id"]
        seen.append(x); items.append(x)

    # ---------- автовокзалы
    terms = []
    for o in O["objects"]:
        if o["kind"] != "terminal":
            continue
        name = o["tags"].get("name") or ""
        if not TERM_YES.search(name) or TERM_NO.search(name):
            continue
        dc = D.code(o["lon"], o["lat"])
        if not dc:
            continue
        dup = [s for s in terms if dist_km(s["lon"], s["lat"], o["lon"], o["lat"]) <= 0.4]
        if dup:   # контур (way) точнее узла; при равенстве — более длинное название
            s = dup[0]
            if (o["id"].startswith("osm:w") and not s["osm"].startswith("osm:w")) or (o["id"][4] == s["osm"][4] and len(name) > len(s["name"])):
                s.update(name=name, lon=o["lon"], lat=o["lat"], osm=o["id"], tags=tags(o))
            continue
        terms.append({"kind": "terminal", "name": name, "lon": o["lon"], "lat": o["lat"], "loc": "osm", "osm": o["id"],
                      "dist": dc, "tags": tags(o), "src": ["osm"]})
    items += terms

    # ---------- переправы
    # Берег определяется строгим попаданием конца линии в дистрикт; допуск 0,5 км — только если ни один конец не попал
    # (контуры INE на реках местами доходят до середины русла, и с допуском «парагвайским» становится и чужой берег).
    ferries, line_ends = [], []
    for ln in sorted(O["ferry_lines"], key=lambda l: -len(l["tags"].get("name") or "")):
        name = ln["tags"].get("name")
        if not name:
            continue
        line_ends += [ln["a"], ln["b"]]
        strict = [(e, D.code(e[0], e[1])) for e in (ln["a"], ln["b"])]
        py = [(e, c) for e, c in strict if c]
        domestic = len(py) == 2
        if not py:
            py = [(e, D.code(e[0], e[1], tol_km=0.5)) for e in (ln["a"], ln["b"])]
            py = [(e, c) for e, c in py if c][:1]
        if not py:
            continue
        (lon, lat), dc = py[0]
        if any(dist_km(f["lon"], f["lat"], lon, lat) <= 1.0 for f in ferries):   # «Moto Bote taxi» ×3 у Кармело-Перальты и т.п.
            continue
        nm = re.sub(r"^(?:Balsa|Lancha)\s*(?:\(Ferry\))?\s*:\s*", "", name).strip()
        ferries.append({"kind": "balsa", "name": nm, "lon": lon, "lat": lat, "loc": "osm", "osm": ln["id"], "dist": dc,
                        "intl": None if domestic else True, "tags": {"operator": ln["tags"]["operator"]} if "operator" in ln["tags"] else {},
                        "src": ["osm"]})
    for o in O["objects"]:
        name = o["tags"].get("name")
        if o["kind"] != "balsa" or not name or re.search(r"\((?:arg|br)\)|sightseeing", name, re.I):
            continue
        dc = D.code(o["lon"], o["lat"])
        if not dc or any(dist_km(e[0], e[1], o["lon"], o["lat"]) <= 1.0 for e in line_ends) or \
                any(dist_km(f["lon"], f["lat"], o["lon"], o["lat"]) <= 1.0 for f in ferries):
            continue
        ferries.append({"kind": "balsa", "name": name, "lon": o["lon"], "lat": o["lat"], "loc": "osm", "osm": o["id"], "dist": dc,
                        "intl": None, "tags": tags(o), "src": ["osm"]})
    for f in ferries:
        near = [p for p in posts if p.get("loc") and p["tipo"] == "Fluvial" and dist_km(p["lon"], p["lat"], f["lon"], f["lat"]) <= 3]
        if near:
            f["dnm"] = min(near, key=lambda p: dist_km(p["lon"], p["lat"], f["lon"], f["lat"]))["id"]
            f["intl"] = True
    items += ferries

    # ---------- ЖД
    for o in O["objects"]:
        if o["id"] in TREN_STATIONS:
            items.append({"kind": "tren", "name": o["tags"].get("name"), "lon": o["lon"], "lat": o["lat"], "loc": "osm", "osm": o["id"],
                          "dist": D.code(o["lon"], o["lat"]), "dnm": "tren-encarnacion-posadas", "tags": tags(o), "src": ["osm"]})

    # ---------- id и slug: уникальные внутри вида
    used = set()
    for x in items:
        base = x.get("id") or (x["kind"] + "-" + slugify(x["name"]))
        if x["kind"] == "frontera":
            base = "paso-" + x["id"]
        s, i = base, 2
        while s in used:
            s = f"{base}-{i}"; i += 1
        used.add(s); x["id"] = s
    for x in items:
        if x.get("dnm"):
            x["dnm"] = "paso-" + x["dnm"]
    out = {"built": "2026-10-21", "osm_date": O["date"], "osm_pbf": O["pbf"], "sources": C["sources"], "items": items}
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    from collections import Counter
    print("transporte:", dict(Counter(x["kind"] for x in items)),
          "аэропорты:", dict(Counter(x["cls"] for x in items if x["kind"] == "aeropuerto")),
          "без точки:", [x["id"] for x in items if not x.get("loc")])

if __name__ == "__main__":
    main()
