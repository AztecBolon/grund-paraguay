#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Пишет/обновляет manifest.json (размер и sha256 каждого файла) в каждой папке data/raw/<источник>/<дата>/.
Поля источника (url, license, source_date) не перезаписываются, если уже заполнены."""
import glob, hashlib, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULTS = {
    "osm": {"source": "OpenStreetMap — выгрузка Geofabrik", "url": "https://download.geofabrik.de/south-america/paraguay-latest.osm.pbf", "license": "ODbL-1.0"},
    "ine": {"source": "INE Paraguay — Portal Geoestadístico (GeoNode/WFS)", "url": "https://geonode.ine.gov.py/", "license": "Decreto 4064/2015; metadatos: public_domain; nota «uso exclusivo para fines estadísticos»"},
    "overture-places": {"source": "Overture Maps — Places", "url": "s3://overturemaps-us-west-2/release/", "license": "CDLA-Permissive-2.0"},
}

for d in sorted(glob.glob(os.path.join(ROOT, "data", "raw", "*", "*"))):
    if not os.path.isdir(d):
        continue
    src = os.path.basename(os.path.dirname(d))
    mp = os.path.join(d, "manifest.json")
    man = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}
    for k, v in DEFAULTS.get(src, {}).items():
        man.setdefault(k, v)
    man.setdefault("fetched_at", os.path.basename(d))
    files = {}
    for f in sorted(os.listdir(d)):
        if f == "manifest.json":
            continue
        h = hashlib.sha256()
        with open(os.path.join(d, f), "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        files[f] = {"bytes": os.path.getsize(os.path.join(d, f)), "sha256": h.hexdigest()}
    man["files"] = files
    json.dump(man, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{src}/{os.path.basename(d)}: {len(files)} файлов")
