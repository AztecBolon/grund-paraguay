#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Список для проверки на месте (решение 08.10.2026, этап 4, п. 2в):
объекты только из одного источника + неразрешённые пары-кандидаты в дубли.

  python3 pipeline/export_proverka.py [encarnacion | gran-asuncion | gran-asuncion-prioritet]  →  docs/proverka-na-meste-<город>.csv

CSV открывается в Excel (UTF-8 с BOM, разделитель «;»). Колонки «Итог …» заполняет местная команда;
заполненный файл можно вернуть — решения перенесутся в data/curation/<город>.json.
"""
import csv, gzip, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUB_RU = {"escuelas": "Учёба", "salud": "Медицина", "farmacias": "Аптеки", "bancos": "Банки и обмен", "supermercados": "Супермаркеты",
          "gastronomia": "Кафе и рестораны", "policia": "Полиция", "gobierno": "Госучреждения", "transporte": "Транспорт",
          "alojamiento": "Гостиницы", "combustible": "АЗС", "iglesias": "Храмы", "compras": "Торговые центры", "parques": "Площади и парки", "escribanias": "Нотариусы"}
SRC = {"ine": "INE", "osm": "OpenStreetMap", "ov": "Overture"}

def city_rows(city, terr):
    d = json.load(gzip.open(os.path.join(ROOT, "site", "build-scripts", "data", f"ciudad-{city}.json.gz"), "rt", encoding="utf-8"))
    S, O, meta = d["streets"], d["objects"], d["meta"]
    rows = []
    for o in sorted(O, key=lambda o: (o["rubric"], o["name"].lower())):
        srcs = {s["src"] for s in o["sources"]}
        if len(srcs) > 1:
            continue
        where = ""
        if o.get("cross"):
            where = f'{S[o["cross"]["a"]]["name"]} / {S[o["cross"]["b"]]["name"]} (~{o["cross"]["m"]} м от перекрёстка)'
        elif o.get("street") is not None:
            where = S[o["street"]]["name"]
        rows.append(["объект", o["sources"][0]["id"], RUB_RU[o["rubric"]], o["name"], where,
                     terr.get(o.get("barrio"), {}).get("name", ""), SRC[next(iter(srcs))], o["lat"], o["lon"],
                     f'https://www.google.com/maps/search/?api=1&query={o["lat"]},{o["lon"]}', "", "", "", ""])
    for p in meta.get("manual_pairs", []):
        rows.append(["пара: дубль?", "", "", f'{p["a"]}  ↔  {p["b"]}', f'{p["dist_m"]} м между точками', "",
                     f'{SRC[p["a_src"]]} / {SRC[p["b_src"]]}', "", "", "", "", "", "", ""])
    return [[meta["name"]] + r for r in rows]

GRAN = ["asuncion", "luque", "san-lorenzo", "capiata", "lambare", "fernando-de-la-mora", "limpio", "nemby", "mariano-roque-alonso",
        "villa-elisa", "itaugua", "san-antonio", "aregua", "ypane", "j-augusto-saldivar"]

def main(city="encarnacion"):
    terr = json.load(gzip.open(os.path.join(ROOT, "site", "build-scripts", "data", "territorios.json.gz"), "rt", encoding="utf-8"))["territorios"]
    out = os.path.join(ROOT, "docs", f"proverka-na-meste-{city}.csv")
    if city == "gran-asuncion-prioritet":   # решение по этапу 5, п. 1а: сначала пары, затем объекты Асунсьона из одного источника
        allr = [r for c in GRAN for r in city_rows(c, terr)]
        rows = [r for r in allr if r[1].startswith("пара")] + [r for r in allr if r[0] == "Asunción" and r[1] == "объект"]
    else:
        rows = [r for c in (GRAN if city == "gran-asuncion" else [city]) for r in city_rows(c, terr)]
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Город", "Что проверить", "ID в источнике", "Рубрика", "Название", "Где (улица / перекрёсток)", "Барио", "Источник",
                    "Широта", "Долгота", "Карта", "Итог: есть на месте? (да / нет / закрыт / не нашли)",
                    "Итог: название верное? (да / правильно так: …)", "Итог: рубрика верная? (да / правильно: …)", "Комментарий"])
        w.writerows(rows)
    print(out, len(rows), "строк")

if __name__ == "__main__":
    main(*(sys.argv[1:] or ["encarnacion"]))
