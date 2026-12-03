#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Этап 6: модуль для сайта Grund Paraguay — ссылки на карту и контурная карта департаментов.

  python3 tools/export_grund_map.py <путь к build-scripts Grund>  →  <...>/map_link.py

Пути департаментов — из той же мини-карты страны, что и на map.grandparaguay.com (INE, Decreto 4064/2015).
На сайте Grund блоки выводятся, только когда MAP_LIVE = True (карта опубликована) — до этого ссылки
вели бы на несуществующий сайт."""
import gzip, json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(gzip.open(os.path.join(HERE, "site", "build-scripts", "data", "territorios.json.gz"), "rt", encoding="utf-8"))
recs, mp = d["territorios"], d["maps"]["PY"]
deps = []
for code, p in sorted(mp["kids"].items()):
    r = recs[code]
    path = "/".join(recs["0000"]["path"]) if code == "00" else "/".join(r["path"])   # «Асунсьон» — страница столицы
    deps.append({"code": code, "name": r["name"], "name_ru": r.get("name_ru") or r["name"], "path": path + "/", "d": p})
sys.path.insert(0, os.path.join(HERE, "site", "build-scripts"))
from pages_inmigrantes import CountryProj
pr = CountryProj(recs)
cities = [("asuncion", "Asunción", "Асунсьон", -57.6359, -25.2822), ("encarnacion", "Encarnación", "Энкарнасьон", -55.8667, -27.3333)]
marks = [{"key": k, "name": es, "name_ru": ru, "xy": pr(lon, lat)} for k, es, ru, lon, lat in cities]
out = os.path.join(sys.argv[1], "map_link.py")
src = f'''# -*- coding: utf-8 -*-
"""Связка с map.grandparaguay.com (справочник и карта Парагвая), этап 6 проекта карты.

Сгенерировано tools/export_grund_map.py репозитория карты — руками не править.
MAP_LIVE = False: пока карта не опубликована, все блоки и ссылки пустые и сборка сайта не меняется.
Чтобы включить связку: MAP_LIVE = True и пересобрать страницы (README, «Как пересобрать сайт»).
Языки карты — RU и ES; для EN/DE ссылки ведут на корень карты (выбор языка там)."""

MAP_LIVE = False
MAP_URL = "https://map.grandparaguay.com"
MAP_LANGS = ("ru", "es")

def map_href(path_by_lang, lang):
    """path_by_lang: {{"ru": "...", "es": "..."}} — путь на карте без языка; для EN/DE — корень карты."""
    if lang in MAP_LANGS:
        return f"{{MAP_URL}}/{{lang}}/{{path_by_lang[lang]}}"
    return MAP_URL + "/"

LABEL = {{
    "footer": {{"ru": "Карта Парагвая", "es": "Mapa del Paraguay", "en": "Map of Paraguay", "de": "Karte von Paraguay"}},
    "map_h": {{"ru": "Карта Парагвая: департаменты и города", "es": "Mapa del Paraguay: departamentos y ciudades",
              "en": "Map of Paraguay: departments and cities", "de": "Karte von Paraguay: Departamentos und Städte"}},
    "map_p": {{"ru": "Нажмите на департамент — откроется его страница в нашем справочнике: дистрикты, население по переписи 2022, школы и медицина. Точки — города, где есть улицы и объекты.",
              "es": "Hacé clic en un departamento para abrir su página en nuestra guía: distritos, población según el Censo 2022, escuelas y salud. Los puntos son ciudades con calles y lugares.",
              "en": "Click a department to open its page in our reference guide (Spanish/Russian): districts, 2022 census population, schools and healthcare. Dots mark cities with streets and places.",
              "de": "Klicken Sie auf ein Departamento, um seine Seite in unserem Nachschlagewerk zu öffnen (Spanisch/Russisch): Distrikte, Einwohner laut Zensus 2022, Schulen und Gesundheit. Punkte markieren Städte mit Straßen und Orten."}},
    "map_src": {{"ru": "Границы: INE Paraguay (Decreto 4064/2015), приблизительные.", "es": "Límites: INE Paraguay (Decreto 4064/2015), aproximados.",
                "en": "Boundaries: INE Paraguay (Decreto 4064/2015), approximate.", "de": "Grenzen: INE Paraguay (Decreto 4064/2015), annähernd."}},
    "immig_h": {{"ru": "Адреса и часы работы", "es": "Direcciones y horarios", "en": "Addresses and opening hours", "de": "Adressen und Öffnungszeiten"}},
    "immig_p": {{"ru": "Офисы миграционной службы, погранпереходы и автовокзалы — с адресами, часами работы и источником — собраны в нашем справочнике:",
                "es": "Las oficinas de Migraciones, los pasos fronterizos y las terminales, con dirección, horario y fuente, están en nuestra guía:",
                "en": "Migration offices, border crossings and bus terminals, with addresses, hours and sources, are listed in our reference guide (Spanish/Russian):",
                "de": "Migrationsbüros, Grenzübergänge und Busterminals mit Adressen, Öffnungszeiten und Quellen stehen in unserem Nachschlagewerk (Spanisch/Russisch):"}},
}}
IMMIG_LINKS = [
    ({{"ru": "immigrantam/migratsionnaya-sluzhba/", "es": "inmigrantes/migraciones/"}},
     {{"ru": "Миграционная служба", "es": "Migraciones", "en": "Migration offices", "de": "Migrationsbehörde"}}),
    ({{"ru": "immigrantam/pogranperekhody/", "es": "inmigrantes/pasos-fronterizos/"}},
     {{"ru": "Погранпереходы", "es": "Pasos fronterizos", "en": "Border crossings", "de": "Grenzübergänge"}}),
    ({{"ru": "immigrantam/avtobusy/", "es": "inmigrantes/omnibus/"}},
     {{"ru": "Автовокзалы и междугородние автобусы", "es": "Terminales y ómnibus", "en": "Bus terminals", "de": "Busterminals"}}),
]

W, H = {mp["w"]}, {mp["h"]}
CTX = "{mp["ctx"]}"
DEPS = {json.dumps(deps, ensure_ascii=False)}
MARKS = {json.dumps(marks, ensure_ascii=False)}

def footer_link(lang):
    if not MAP_LIVE:
        return ""
    return f'<li><a href="{{map_href({{"ru": "", "es": ""}}, lang)}}">{{LABEL["footer"][lang]}}</a></li>'

def paraguay_map_block(lang):
    """Контурная карта департаментов с кликабельными областями (отложенный пункт 4.x plan-dekora-i-perelinkovki)."""
    if not MAP_LIVE:
        return ""
    nm = "name_ru" if lang == "ru" else "name"
    areas = "".join(f'<a href="{{map_href({{"ru": d["path"], "es": d["path"]}}, lang)}}" aria-label="{{d[nm]}}"><path d="{{d["d"]}}"><title>{{d[nm]}}</title></path></a>' for d in DEPS)
    dots = "".join(f'<a href="{{map_href({{"ru": "calles-y-lugares/", "es": "calles-y-lugares/"}}, lang)}}" aria-label="{{m[nm]}}"><circle cx="{{m["xy"][0]}}" cy="{{m["xy"][1]}}" r="4.5"/><title>{{m[nm]}}</title></a>' for m in MARKS)
    svg = (f'<svg class="py-map" viewBox="0 0 {{W}} {{H}}" role="img" aria-label="{{LABEL["map_h"][lang]}}">'
           f'<path class="py-map-ctx" d="{{CTX}}"/><g class="py-map-deps">{{areas}}</g><g class="py-map-dots">{{dots}}</g></svg>')
    return (f'<section class="py-map-block"><div class="prose"><h2>{{LABEL["map_h"][lang]}}</h2><p>{{LABEL["map_p"][lang]}}</p></div>'
            f'{{svg}}<p class="py-map-src">{{LABEL["map_src"][lang]}}</p></section>')

def immigrant_links_block(lang):
    if not MAP_LIVE:
        return ""
    lis = "".join(f'<li><a href="{{map_href(p, lang)}}">{{lab[lang]}}</a></li>' for p, lab in IMMIG_LINKS)
    return f'<section style="padding-top:0;"><div class="prose"><h2>{{LABEL["immig_h"][lang]}}</h2><p>{{LABEL["immig_p"][lang]}}</p><ul>{{lis}}</ul></div></section>'

# Стили — вставляются в страницу вместе с блоком (свои классы py-map-*, общий CSS сайта не меняется).
MAP_CSS = ("<style>.py-map-block{{max-width:760px;margin:0 auto;padding:0 20px 32px}}.py-map{{width:100%;max-width:420px;display:block;margin:12px auto}}"
           ".py-map-ctx{{fill:#f3efe6;stroke:#8a7a5c;stroke-width:1.2}}.py-map-deps path{{fill:#f3efe6;stroke:#b9ab8c;stroke-width:.7;cursor:pointer}}"
           ".py-map-deps a:hover path,.py-map-deps a:focus path{{fill:#e2d6bb}}.py-map-dots circle{{fill:#8a2d1c;stroke:#fff;stroke-width:1.5}}"
           ".py-map-src{{font-size:12px;color:#777;text-align:center}}</style>")
'''
open(out, "w", encoding="utf-8").write(src)
print(out, len(deps), "департаментов")
