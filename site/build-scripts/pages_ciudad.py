#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Этап 4: улицы и объекты города (пилот — Encarnación), RU + ES.

Данные — build-scripts/data/ciudad-<город>.json.gz (готовит pipeline/prepare_site_ciudad.py).
Адреса (от страницы дистрикта):
  .../encarnacion/calles/                    указатель улиц
  .../encarnacion/calles/<улица>/            страница улицы: объекты, перекрёстки, барио, источники
  .../encarnacion/lugares/                   рубрики
  .../encarnacion/lugares/<рубрика>/         список объектов рубрики
  .../encarnacion/lugares/<рубрика>/<объект>/ страница объекта
  /<lang>/calles-y-lugares/                  раздел «Улицы и объекты» (пункт меню)
Правила: только факты из данных; номеров домов нет — место описывается улицей, перекрёстком и ориентирами;
у каждого блока источник; контакты — только с указанием источника; «источники расходятся» — где названия разные.
"""
import gzip, json, os, html, re
from urllib.parse import quote
from collections import defaultdict, Counter
from build import (DOMAIN, LANGS, page, register, slug, rel, breadcrumbs, schema_breadcrumb, icon, ad_slot)
from pages_territorios import fmt, first_letter, LETTERS, display_name

HERE = os.path.dirname(os.path.abspath(__file__))
E = html.escape
import glob as _glob
# Города — по готовым данным (pipeline/prepare_site_ciudad.py): Энкарнасьон (пилот), затем Gran Asunción
CITIES = sorted(os.path.basename(f)[7:-8] for f in _glob.glob(os.path.join(HERE, "data", "ciudad-*.json.gz")))
CITIES.sort(key=lambda c: (c != "encarnacion", c != "asuncion", c))
# Русские формы: именительный, родительный, предложный. Для остальных городов — испанское название без склонения.
RU_FORMS = {"encarnacion": ("Энкарнасьон", "Энкарнасьона", "Энкарнасьоне"), "asuncion": ("Асунсьон", "Асунсьона", "Асунсьоне")}
def ru_forms(city, name):
    return RU_FORMS.get(city, (name, name, name))

RUB = {   # ключ: (slug ES, RU, ES, тип schema.org)
    "escuelas":      ("educacion", "Учёба", "Educación", "School"),
    "salud":         ("salud", "Медицина", "Salud", "MedicalClinic"),
    "farmacias":     ("farmacias", "Аптеки", "Farmacias", "Pharmacy"),
    "bancos":        ("bancos-y-cambios", "Банки и обмен валюты", "Bancos y casas de cambio", "BankOrCreditUnion"),
    "supermercados": ("supermercados", "Супермаркеты и продукты", "Supermercados y despensas", "GroceryStore"),
    "gastronomia":   ("gastronomia", "Кафе и рестораны", "Gastronomía", "FoodEstablishment"),
    "policia":       ("policia", "Полиция", "Policía", "PoliceStation"),
    "gobierno":      ("instituciones-publicas", "Госучреждения", "Instituciones públicas", "GovernmentOffice"),
    "transporte":    ("transporte", "Транспорт", "Transporte", "BusStation"),
    "alojamiento":   ("alojamiento", "Гостиницы и хостелы", "Alojamiento", "LodgingBusiness"),
    "combustible":   ("estaciones-de-servicio", "АЗС", "Estaciones de servicio", "GasStation"),
    "iglesias":      ("iglesias", "Храмы", "Iglesias y templos", "PlaceOfWorship"),
    "compras":       ("centros-comerciales", "Торговые центры", "Centros comerciales", "ShoppingCenter"),
    "parques":       ("plazas-y-parques", "Площади и парки", "Plazas y parques", "Park"),
    "escribanias":   ("escribanias", "Нотариусы (escribanías)", "Escribanías", "Notary"),
}
RUB_ORDER = list(RUB)
SRC = {
    "ine": {"ru": "INE Paraguay", "es": "INE Paraguay", "lic": "Decreto 4064/2015"},
    "osm": {"ru": "OpenStreetMap", "es": "OpenStreetMap", "lic": "ODbL 1.0, © OpenStreetMap contributors"},
    "ov":  {"ru": "Overture Maps", "es": "Overture Maps", "lic": "CDLA-Permissive 2.0"},
}
SRC_DATE = {"osm": "05.10.2026 (данные на 03.10.2026)", "ov": "релиз 2026-09-23.1", "ine_vias": "06.11.2023", "ine_poi": "01.08.2025 / 05.02.2026"}
SRC_DATE_ES = {"osm": "05/10/2026 (datos al 03/10/2026)", "ov": "versión 2026-09-23.1", "ine_vias": "06/11/2023", "ine_poi": "01/08/2025 / 05/02/2026"}

T = {
"ru": dict(
    country="Парагвай", hub_title="Улицы и объекты", streets="Улицы", places="Объекты", street="Улица",
    hub_lead="Улицы и организации городов с описанием места через улицу, перекрёсток и ориентиры — номеров домов в открытых данных Парагвая почти нет. Энкарнасьон и 15 городов Большого Асунсьона.",
    grp_enc="Итапуа", grp_gran="Большой Асунсьон",
    pilot="Пилотный город", streets_n="улиц", objects_n="объектов",
    streets_title="Улицы {city} — указатель", streets_desc="Все {n} улиц {city} по алфавиту: объекты на улице, перекрёстки, барио. По данным INE и OpenStreetMap.",
    streets_lead="{n} улиц с названием по данным INE («Vías Paraguay 2022») и OpenStreetMap. Номеров домов в открытых данных нет, поэтому на странице улицы — объекты на ней, перекрёстки и барио, через которые она проходит.",
    places_title="Объекты {city} по рубрикам", places_desc="{n} учреждений и организаций {city} в {r} рубриках: школы, медицина, аптеки, банки, гостиницы и другие. Источник у каждой записи.",
    places_lead="{n} объектов в {r} рубриках из трёх источников: госслои INE, OpenStreetMap и Overture Maps. Если объект есть в нескольких источниках, он показан один раз со списком всех источников.",
    rub_title="{rub} — {city}", rub_desc="{rub} в {city}: {n} объектов с улицей, перекрёстком и барио. Источники: {src}.",
    rub_lead="{n} объектов рубрики «{rub}» в дистрикте {city}. Место каждого описано через улицу и ближайший перекрёсток.",
    rub_incomplete="Список неполный: в открытых данных есть не все заведения. По переписи 2022 (INE) в дистрикте {n} точек этого вида деятельности.",
    by_barrio="барио", no_street="улица не определена", on_map="Показать на карте", big_map="Открыть на большой карте →",
    map_h="На карте", map_btn="Интерактивная карта", map_alt="Расположение на карте дистрикта",
    km="км", m="м", length="Длина", barrio_lbl="Барио", barrios_h="Барио, через которые проходит улица", cross_h="Перекрёстки",
    objects_h="Объекты на улице", objects_none="Объектов, привязанных к этой улице, в данных нет.",
    src_h="Источники и оговорки", names_h="Название в источниках", in_ine="в INE", in_osm="в OpenStreetMap",
    diverge="Источники расходятся: INE и OpenStreetMap называют эту улицу по-разному.",
    no_numbers="Номеров домов в открытых данных нет — дома на улице не перечисляются.",
    only_osm="Улица есть только в OpenStreetMap — в слое улиц INE её нет или она без названия.",
    only_ine="Улица есть только в слое INE — в OpenStreetMap у неё нет названия.",
    mojibake="В названии INE часть букв потеряна при выгрузке источника («?»), поэтому показано написание OpenStreetMap.",
    where_h="Где находится", address_src="Адрес по данным источника", landmark_cross_esq="угол {a} и {b}",
    landmark_cross_casi="{a}, примерно в {m} м от перекрёстка с {b}", landmark_street="{a}, примерно в {m} м",
    barrio="Барио", coords="Координаты", contacts_h="Контакты", phone="Телефон", website="Сайт", hours="Часы работы",
    contacts_note="Контакты — как указано в источнике; мы их не проверяли.", updated="обновлено",
    transit_h="Как добраться", stops="Ближайшие остановки (OpenStreetMap)", stop_noname="Остановка без названия",
    stops_none="В OpenStreetMap рядом (до 600 м) нет отмеченных остановок.", no_routes="Номеров маршрутов нет: открытых данных об автобусах этого города нет.",
    lines="линии по OSM", lines_note="Линии — по OpenStreetMap на 03.10.2026: данные неполные, а сеть Большого Асунсьона меняется реформой транспорта. Уточняйте на остановке.",
    addr_h="Номера домов", addr_txt="В OpenStreetMap номер указан у {n} домов на этой улице (от {a} до {b}). Отдельных страниц домов нет.",
    near_h="Рядом", landmarks="Ориентиры", infra="В радиусе 500 м",
    sources_list="Записи в источниках", type_="тип", sector="сектор", public="публичный", private="частный",
    obj_disclaimer="Сведения собраны из открытых данных и могут быть неполными или устаревшими. Сайт не официальный.",
    single_src="Объект есть только в одном источнике. При выборочной проверке по Street View такие записи чаще оказывались устаревшими или неточными, чем записи, совпавшие в нескольких источниках.",
    multi_src="Объект совпал в нескольких независимых источниках.",
    street_disclaimer="Границы барио INE приблизительные и не имеют юридической силы.",
    kicker_street="Улица · {city}", kicker_obj="{rub} · {city}",
    nearest_cross="Ближайший перекрёсток", streets_letter="Улицы на букву",
    city_streets_link="Все улицы {city} →", city_places_link="Все объекты по рубрикам →",
    barrio_block_h="Улицы и объекты барио", barrio_streets="Улицы", barrio_objects="Объекты",
    disclaimer_short="Источники: INE, OpenStreetMap, Overture Maps.",
    no_lines_a="У ближайших остановок в OpenStreetMap не отмечены линии. Официальных открытых данных о маршрутах Большого Асунсьона нет.",
    pat_title="Наследие Асунсьона: исторический центр и охраняемые здания", pat_h1="Наследие Асунсьона",
    pat_desc="Здания исторического центра Асунсьона и объекты, объявленные культурным наследием: где находятся, статус и источник у каждого.",
    pat_lead="Здания исторического центра, которые Национальный секретариат культуры (SNC) называет знаковыми, и объекты Асунсьона, объявленные культурным наследием. Статус каждого — со ссылкой на документ. Это не полный реестр: по данным SNC, в каталоге исторического центра около 200 зданий, а сам каталог в открытом доступе не опубликован.",
    pat_centro="Исторический центр: знаковые места по SNC", pat_decl="Объявлены наследием (резолюции SNC)", pat_osm="Отмечены как исторические здания в OpenStreetMap", pat_zona="Наследие в других городах Большого Асунсьона",
    pat_st_snc2014="SNC: знаковый объект исторического центра (статья от 21.05.2014)", pat_st_decl="Объявлен наследием SNC, {d}", pat_st_osm="OpenStreetMap: <code>historic=heritage_building</code>; официальный статус не проверен",
    pat_loc_osm="точка по OpenStreetMap", pat_loc_approx="точка приблизительная: по перекрёстку из адреса в документе", pat_loc_none="место на карте не указываем: в документе нет адреса или здание не удалось однозначно найти",
    pat_doc="документ", pat_addr="Адрес в документе", pat_near="Рядом", pat_note="Статус «объявлен наследием» указан по публикациям SNC. Возможны более поздние решения, которых нет на сайте SNC. Сайт не официальный.",
    pat_link="Наследие и исторический центр →",
    immig_link="Иммигрантам: миграционная служба, документы, консульства, погранпереходы →",
),
"es": dict(
    country="Paraguay", hub_title="Calles y lugares", streets="Calles", places="Lugares", street="Calle",
    hub_lead="Calles e instituciones de las ciudades, con la ubicación descrita por calle, cruce y puntos de referencia: los datos abiertos del Paraguay casi no tienen números de casa. Encarnación y las 15 ciudades del Gran Asunción.",
    grp_enc="Itapúa", grp_gran="Gran Asunción",
    pilot="Ciudad piloto", streets_n="calles", objects_n="lugares",
    streets_title="Calles de {city} — índice", streets_desc="Las {n} calles de {city} por orden alfabético: lugares, cruces y barrios de cada calle. Datos del INE y OpenStreetMap.",
    streets_lead="{n} calles con nombre según el INE («Vías Paraguay 2022») y OpenStreetMap. Los datos abiertos no tienen números de casa: en la página de cada calle están sus lugares, cruces y los barrios que atraviesa.",
    places_title="Lugares de {city} por categoría", places_desc="{n} instituciones y comercios de {city} en {r} categorías: escuelas, salud, farmacias, bancos, alojamiento y más. Con la fuente de cada registro.",
    places_lead="{n} lugares en {r} categorías de tres fuentes: capas del INE, OpenStreetMap y Overture Maps. Si un lugar figura en varias fuentes, se muestra una sola vez con todas sus fuentes.",
    rub_title="{rub} en {city}", rub_desc="{rub} en {city}: {n} lugares con calle, cruce y barrio. Fuentes: {src}.",
    rub_lead="{n} lugares de la categoría «{rub}» en el distrito de {city}. La ubicación de cada uno se describe por calle y cruce más cercano.",
    rub_incomplete="La lista es incompleta: los datos abiertos no incluyen todos los locales. Según el Censo 2022 (INE), el distrito tiene {n} unidades económicas de este rubro.",
    by_barrio="barrio", no_street="calle no determinada", on_map="Ver en el mapa", big_map="Abrir en el mapa grande →",
    map_h="En el mapa", map_btn="Mapa interactivo", map_alt="Ubicación en el mapa del distrito",
    km="km", m="m", length="Longitud", barrio_lbl="Barrios", barrios_h="Barrios que atraviesa la calle", cross_h="Cruces",
    objects_h="Lugares sobre la calle", objects_none="No hay lugares asociados a esta calle en los datos.",
    src_h="Fuentes y advertencias", names_h="Nombre en las fuentes", in_ine="en el INE", in_osm="en OpenStreetMap",
    diverge="Las fuentes no coinciden: el INE y OpenStreetMap dan nombres distintos a esta calle.",
    no_numbers="Los datos abiertos no tienen números de casa: no se listan viviendas.",
    only_osm="La calle figura solo en OpenStreetMap: en la capa de vías del INE no está o no tiene nombre.",
    only_ine="La calle figura solo en la capa del INE: en OpenStreetMap no tiene nombre.",
    mojibake="En el nombre del INE se perdieron letras en la descarga de la fuente («?»); se muestra la grafía de OpenStreetMap.",
    where_h="Dónde queda", address_src="Dirección según la fuente", landmark_cross_esq="{a} esq. {b}",
    landmark_cross_casi="{a} casi {b} (a unos {m} m del cruce)", landmark_street="{a}, a unos {m} m",
    barrio="Barrio", coords="Coordenadas", contacts_h="Contacto", phone="Teléfono", website="Sitio web", hours="Horario",
    contacts_note="Datos de contacto tal como figuran en la fuente; no fueron verificados.", updated="actualizado",
    transit_h="Cómo llegar", stops="Paradas más cercanas (OpenStreetMap)", stop_noname="Parada sin nombre",
    stops_none="OpenStreetMap no tiene paradas marcadas a menos de 600 m.", no_routes="Sin números de líneas: no hay datos abiertos de los ómnibus de esta ciudad.",
    lines="líneas según OSM", lines_note="Líneas según OpenStreetMap al 03/10/2026: los datos son incompletos y la red del Gran Asunción cambia con la reforma del transporte. Verificá en la parada.",
    addr_h="Números de casa", addr_txt="En OpenStreetMap figura el número de {n} casas de esta calle (del {a} al {b}). No hay páginas por casa.",
    near_h="Cerca", landmarks="Puntos de referencia", infra="En un radio de 500 m",
    sources_list="Registros en las fuentes", type_="tipo", sector="sector", public="público", private="privado",
    obj_disclaimer="Información reunida de datos abiertos; puede estar incompleta o desactualizada. Este no es un sitio oficial.",
    single_src="Este lugar figura en una sola fuente. En la verificación por muestreo con Street View, estos registros resultaron desactualizados o inexactos con más frecuencia que los que coinciden en varias fuentes.",
    multi_src="Este lugar coincide en varias fuentes independientes.",
    street_disclaimer="Los límites de barrios del INE son aproximados y no tienen alcance legal.",
    kicker_street="Calle · {city}", kicker_obj="{rub} · {city}",
    nearest_cross="Cruce más cercano", streets_letter="Calles con la letra",
    city_streets_link="Todas las calles de {city} →", city_places_link="Todos los lugares por categoría →",
    barrio_block_h="Calles y lugares del barrio", barrio_streets="Calles", barrio_objects="Lugares",
    disclaimer_short="Fuentes: INE, OpenStreetMap, Overture Maps.",
    no_lines_a="OpenStreetMap no indica líneas en las paradas cercanas. No hay datos abiertos oficiales de los recorridos del Gran Asunción.",
    pat_title="Patrimonio de Asunción: Centro Histórico y bienes declarados", pat_h1="Patrimonio de Asunción",
    pat_desc="Edificios del Centro Histórico de Asunción y bienes declarados patrimonio cultural: ubicación, estado y fuente de cada uno.",
    pat_lead="Edificios del Centro Histórico que la Secretaría Nacional de Cultura (SNC) señala como emblemáticos y bienes de Asunción declarados patrimonio cultural, con enlace al documento de cada estado. No es un registro completo: según la SNC, el catálogo del Centro Histórico tiene unos 200 inmuebles y no está publicado en línea.",
    pat_centro="Centro Histórico: lugares emblemáticos según la SNC", pat_decl="Declarados patrimonio (resoluciones de la SNC)", pat_osm="Marcados como edificios históricos en OpenStreetMap", pat_zona="Patrimonio en otras ciudades del Gran Asunción",
    pat_st_snc2014="SNC: lugar emblemático del Centro Histórico (artículo del 21/05/2014)", pat_st_decl="Declarado por la SNC, {d}", pat_st_osm="OpenStreetMap: <code>historic=heritage_building</code>; estado oficial no verificado",
    pat_loc_osm="punto según OpenStreetMap", pat_loc_approx="punto aproximado: cruce de calles de la dirección del documento", pat_loc_none="sin punto en el mapa: el documento no tiene dirección o el edificio no se pudo ubicar con certeza",
    pat_doc="documento", pat_addr="Dirección en el documento", pat_near="Cerca", pat_note="El estado de «declarado» se basa en las publicaciones de la SNC; puede haber resoluciones posteriores no publicadas en su sitio. Este no es un sitio oficial.",
    pat_link="Patrimonio y Centro Histórico →",
    immig_link="Para inmigrantes: Migraciones, documentos, consulados, pasos fronterizos →",
),
}

# Перепись 2022 (INE, экономические единицы): число точек по виду деятельности — для оценки полноты рубрики.
# Заполняется pipeline/prepare_site_ciudad.py → meta.census_units; здесь только подпись.

def rub_label(r, lang):
    return RUB[r][1] if lang == "ru" else RUB[r][2]

def load(city):
    with gzip.open(os.path.join(HERE, "data", f"ciudad-{city}.json.gz"), "rt", encoding="utf-8") as f:
        return json.load(f)

_CACHE = {}
def city_data(city):
    if city not in _CACHE:
        p = os.path.join(HERE, "data", f"ciudad-{city}.json.gz")
        _CACHE[city] = load(city) if os.path.exists(p) else None
    return _CACHE[city]

# ------------------------------------------------------------------ адреса страниц
def base_dir(recs, d):
    return "/".join(recs[d["meta"]["districts"][0]]["path"]) + "/"

def s_streets(b): return b + "calles/index.html"
def s_street(b, s): return b + f"calles/{s['slug']}/index.html"
def s_places(b): return b + "lugares/index.html"
def s_rub(b, r): return b + f"lugares/{RUB[r][0]}/index.html"
def s_obj(b, o): return b + f"lugares/{RUB[o['rubric']][0]}/{o['slug']}/index.html"

def register_all(recs):
    """Регистрирует страницы города (нужно до сборки страниц территорий — на них ставятся ссылки)."""
    register("obekty", {l: "calles-y-lugares/index.html" for l in LANGS})
    for city in CITIES:
        d = city_data(city)
        if not d:
            continue
        b = base_dir(recs, d)
        register(f"c:{city}:calles", {l: s_streets(b) for l in LANGS})
        register(f"c:{city}:lugares", {l: s_places(b) for l in LANGS})
        if city == "asuncion" and os.path.exists(PAT_FILE):
            register("c:asuncion:patrimonio", {l: b + "patrimonio/index.html" for l in LANGS})
        for r in {o["rubric"] for o in d["objects"]}:
            register(f"c:{city}:r:{r}", {l: s_rub(b, r) for l in LANGS})
        for s in d["streets"]:
            register(f"c:{city}:s:{s['id']}", {l: s_street(b, s) for l in LANGS})
        for o in d["objects"]:
            register(f"c:{city}:o:{o['id']}", {l: s_obj(b, o) for l in LANGS})

# ------------------------------------------------------------------ общие куски
def ldesc(o, S, lang):
    """Описание места: «A esq. B» / «A casi B» / «A, ~N м»."""
    t = T[lang]
    if o.get("cross") and o["cross"]["m"] <= 200:
        a, b, m = S[o["cross"]["a"]]["name"], S[o["cross"]["b"]]["name"], o["cross"]["m"]
        if o.get("street") is not None and o["street"] not in (o["cross"]["a"], o["cross"]["b"]):
            return t["landmark_street"].format(a=E(S[o["street"]]["name"]), m=o["street_m"])
        return (t["landmark_cross_esq"] if m <= 35 else t["landmark_cross_casi"]).format(a=E(a), b=E(b), m=m)
    if o.get("street") is not None:
        return t["landmark_street"].format(a=E(S[o["street"]]["name"]), m=o["street_m"])
    return ""

def map_card(lang, ps, mm_key, inner_svg, geo, bbox, big_q, extra=""):
    t = T[lang]
    up_root = "../" * ps.count("/") + "../"
    karta = slug("karta", lang)
    mp_w, mp_h = MAPS[mm_key]["w"], MAPS[mm_key]["h"]
    svg = (f'<svg class="minimap" viewBox="0 0 {mp_w} {mp_h}" role="img" aria-label="{t["map_alt"]}">'
           f'<image href="{up_root}assets/maps/{mm_key}.svg" x="0" y="0" width="{mp_w}" height="{mp_h}"/>{inner_svg}</svg>')
    return (f'<div class="card mapcard" data-terr-map data-root="{up_root}" data-bbox="{json.dumps(bbox)}">'
            f'<script type="application/geo+json">{json.dumps(geo, separators=(",", ":"))}</script>'
            f'<h2>{t["map_h"]}</h2><div class="tm-holder">{svg}</div>'
            f'<div class="tm-actions"><button type="button" class="tm-open">{t["map_btn"]}</button>'
            f'<a href="{rel(ps, karta)}?{big_q}">{t["big_map"]}</a></div>{extra}</div>')

def dl(rows):
    return "<dl class='facts'>" + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in rows if b) + "</dl>"

def km(m, lang):
    if m is None:
        return None
    return f'{fmt(m / 1000, lang, 1)} {T[lang]["km"]}' if m >= 1000 else f'{fmt(m, lang)} {T[lang]["m"]}'

def join_names(names, lang, n=3):
    names = list(names)
    if len(names) <= 1:
        return "".join(names)
    head = names[:n]
    conj = " и " if lang == "ru" else " y "
    if len(names) > n:
        return ", ".join(head) + (" и др." if lang == "ru" else " y otros")
    return ", ".join(head[:-1]) + conj + head[-1]

MAPS = {}
# В Асунсьоне у многих остановок OSM в name записан список линий («1, 5, 6-2, 13…») — это не название
ROUTE_LIST = re.compile(r"^(?=.*\d)\s*[\w-]{1,6}(\s*[,;/]\s*[\w-]{1,6})+\s*$")
PAT_FILE = os.path.join(os.path.dirname(os.path.dirname(HERE)), "data", "curation", "patrimonio-asuncion.json")

# ------------------------------------------------------------------ сборка
def build(recs, maps):
    MAPS.update(maps)
    n = 0
    for city in CITIES:
        d = city_data(city)
        if not d:
            continue
        n += build_city(city, d, recs)
        if city == "asuncion" and os.path.exists(PAT_FILE):
            n += build_patrimonio(d, recs)
    build_hub(recs)
    print(f"ciudad: {n} страниц")

def build_hub(recs):
    for lang in LANGS:
        t = T[lang]
        ps = slug("obekty", lang)
        groups = {"enc": [], "gran": []}
        for city in CITIES:
            d = city_data(city)
            if not d:
                continue
            dist = recs[d["meta"]["districts"][0]]
            nm = dist.get("name_ru") if lang == "ru" and dist.get("name_ru") else dist["name"]
            pop = (dist.get("census") or {}).get("pob1") or 0
            row = (pop, f'<li><b>{E(nm)}</b> <span class="muted">{E(display_name(recs[dist["dpto"]]["name"])) if dist["dpto"] != "00" else ""}</span><br>'
                        f'<a href="{rel(ps, slug(f"c:{city}:calles", lang))}">{t["streets"]}</a> <span class="muted">{fmt(len(d["streets"]), lang)}</span> · '
                        f'<a href="{rel(ps, slug(f"c:{city}:lugares", lang))}">{t["places"]}</a> <span class="muted">{fmt(len(d["objects"]), lang)}</span></li>')
            groups["enc" if dist["zone"] == "B" else "gran"].append(row)
        secs = ""
        for g, h in (("enc", t["grp_enc"]), ("gran", t["grp_gran"])):
            if groups[g]:
                items = "".join(r for _, r in sorted(groups[g], key=lambda x: -x[0]))
                secs += f'<section class="card"><h2>{h} <span class="count">{len(groups[g])}</span></h2><ul class="list-rows">{items}</ul></section>'
        body = (f'<div class="layout">{breadcrumbs([(t["country"], rel(ps, slug("home", lang))), (t["hub_title"], None)])}'
                f'<h1 class="page-h1">{t["hub_title"]}</h1><p class="lead">{t["hub_lead"]}</p>{secs}</div>')
        page("obekty", lang, f'{t["hub_title"]} — Paraguay Map', E(t["hub_lead"][:155]), body,
             schema_breadcrumb([(t["country"], f"/{lang}/"), (t["hub_title"], f"/{lang}/{ps[:-10]}")]))

def build_city(city, d, recs):
    S, O, meta = d["streets"], d["objects"], d["meta"]
    dcode = meta["districts"][0]
    dist = recs[dcode]; dep = recs[dist["dpto"]]
    mm_key = meta["map_key"]
    b = base_dir(recs, d)
    count = 0
    by_rub = defaultdict(list)
    for o in O:
        by_rub[o["rubric"]].append(o)
    census = meta.get("census_units", {})
    for lang in LANGS:
        t = T[lang]
        city_nm = dist.get("name_ru") if lang == "ru" and dist.get("name_ru") else dist["name"]
        city_gen = ru_forms(city, city_nm)[1] if lang == "ru" else city_nm
        city_prep = ru_forms(city, city_nm)[2] if lang == "ru" else city_nm
        dep_nm = dep.get("name_ru") if lang == "ru" and dep.get("name_ru") else dep["name"]
        dist_slug = slug(f"t:{dcode}", lang)
        cap = dist["dpto"] == "00"   # Асунсьон — столица, отдельной страницы департамента нет
        dep_slug = None if cap else slug(f"t:{dist['dpto']}", lang)
        idx_slug = slug("territorii", lang)

        def crumbs(ps, tail):
            base = [(t["country"], rel(ps, idx_slug))] + ([] if cap else [(display_name(dep["name"]), rel(ps, dep_slug))]) + [(display_name(dist["name"]), rel(ps, dist_slug))]
            return breadcrumbs(base + tail)

        def bc_schema(tail):
            items = [(t["country"], f"/{lang}/territorios/")] + ([] if cap else [(dep["name"], f"/{lang}/{dep_slug[:-10]}")]) + [(dist["name"], f"/{lang}/{dist_slug[:-10]}")]
            return schema_breadcrumb(items + tail)

        # ---------- указатель улиц
        ps = slug(f"c:{city}:calles", lang)
        groups = defaultdict(list)
        for s in sorted(S, key=lambda s: s["name"].lower()):
            groups[first_letter(s["name"]) or "#"].append(s)
        order = sorted(groups, key=lambda L: (L == "#", LETTERS.index(L) if L in LETTERS else 99))
        letters = "".join(f'<a href="#l-{"0-9" if L == "0–9" else ("enie" if L == "Ñ" else L.lower())}">{L}</a>' for L in order)
        secs = []
        for L in order:
            lis = "".join(f'<li><a href="{rel(ps, slug(f"c:{city}:s:{s["id"]}", lang))}">{E(s["name"])}</a>'
                          + (f' <span class="muted">{len(s["objects"])}</span>' if s["objects"] else "") + "</li>" for s in groups[L])
            secs.append(f'<section class="card" id="l-{"0-9" if L == "0–9" else ("enie" if L == "Ñ" else L.lower())}"><h2>{L} <span class="count">{len(groups[L])}</span></h2><ul class="cols">{lis}</ul></section>')
        title = t["streets_title"].format(city=city_gen, n=len(S))
        body = (f'<div class="layout">{crumbs(ps, [(t["streets"], None)])}<h1 class="page-h1">{E(title.split(" — ")[0])}</h1>'
                f'<p class="lead">{t["streets_lead"].format(n=fmt(len(S), lang))}</p><nav class="letters">{letters}</nav>{"".join(secs)}'
                f'<p><a href="{rel(ps, slug(f"c:{city}:lugares", lang))}">{t["city_places_link"]}</a></p></div>')
        page(f"c:{city}:calles", lang, E(title), E(t["streets_desc"].format(city=city_gen, n=len(S))), body,
             bc_schema([(t["streets"], f"/{lang}/{ps[:-10]}")]), nav_active="obekty", quiet=True)
        count += 1

        # ---------- страницы улиц
        for s in S:
            ps = slug(f"c:{city}:s:{s['id']}", lang)
            objs = [O[i] for i in s["objects"]]
            bars = [recs[c] for c in s["barrios"] if c in recs]
            cross = [(S[int(j)], pt) for j, pt in s["cross"]]
            # вводный абзац — только из фактов
            parts = []
            if lang == "ru":
                parts.append(f'{E(s["name"])} — улица в {E(city_prep)}{f" (департамент {E(dep_nm)})" if dist["dpto"] != "00" else ""}'
                             + (f', длина около {km(s["len_m"], lang)}' if s.get("len_m") else "") + ".")
                if bars:
                    parts.append(("Проходит через барио " if len(bars) > 1 else "Находится в барио ") + join_names([E(x["name"]) for x in bars], lang, 4) + ".")
                if cross:
                    parts.append(f'Пересекается с {len(cross)} улицами, в том числе с ' + join_names([E(c[0]["name"]) for c in cross[:3]], lang) + ".")
                if objs:
                    rc = Counter(o["rubric"] for o in objs)
                    parts.append(f'На улице {len(objs)} объектов из нашего справочника: ' + ", ".join(f'{rub_label(r, lang).lower()} — {v}' for r, v in rc.most_common(3)) + ".")
            else:
                parts.append(f'{E(s["name"])} es una calle de {E(city_nm)}{f" (departamento de {E(dep_nm)})" if dist["dpto"] != "00" else ""}'
                             + (f', de unos {km(s["len_m"], lang)} de longitud' if s.get("len_m") else "") + ".")
                if bars:
                    parts.append(("Atraviesa los barrios " if len(bars) > 1 else "Está en el barrio ") + join_names([E(x["name"]) for x in bars], lang, 4) + ".")
                if cross:
                    parts.append(f'Se cruza con {len(cross)} calles, entre ellas ' + join_names([E(c[0]["name"]) for c in cross[:3]], lang) + ".")
                if objs:
                    rc = Counter(o["rubric"] for o in objs)
                    parts.append(f'Sobre la calle hay {len(objs)} lugares de la guía: ' + ", ".join(f'{rub_label(r, lang).lower()}: {v}' for r, v in rc.most_common(3)) + ".")
            lead = " ".join(parts)
            alt = [n for n in s["ine_names"] + s["osm_names"] if n != s["name"]]
            sub = f'<p class="alt-name">{E(" · ".join(dict.fromkeys(alt)))}</p>' if alt else ""
            # объекты по рубрикам
            if objs:
                g = defaultdict(list)
                for o in objs:
                    g[o["rubric"]].append(o)
                blocks = "".join(f'<h3>{rub_label(r, lang)} <span class="muted">{len(g[r])}</span></h3><ul class="near">'
                                 + "".join(f'<li><a href="{rel(ps, slug(f"c:{city}:o:{o["id"]}", lang))}">{E(o["name"])}</a>'
                                           f' <span class="muted">{ldesc(o, S, lang)}</span></li>' for o in sorted(g[r], key=lambda o: o["name"].lower()))
                                 + "</ul>" for r in RUB_ORDER if r in g)
                ob = f'<section class="card" id="lugares"><h2>{t["objects_h"]} <span class="count">{len(objs)}</span></h2>{blocks}</section>'
            else:
                ob = f'<section class="card" id="lugares"><h2>{t["objects_h"]}</h2><p class="muted">{t["objects_none"]}</p></section>'
            cr = ""
            if cross:
                cr = (f'<section class="card" id="cruces"><h2>{t["cross_h"]} <span class="count">{len(cross)}</span></h2><ul class="cols">'
                      + "".join(f'<li><a href="{rel(ps, slug(f"c:{city}:s:{c["id"]}", lang))}">{E(c["name"])}</a></li>' for c, _ in cross) + "</ul></section>")
            br = ""
            if bars:
                br = (f'<section class="card" id="barrios"><h2>{t["barrios_h"]} <span class="count">{len(bars)}</span></h2><ul class="cols">'
                      + "".join(f'<li><a href="{rel(ps, slug(f"t:{x["code"]}", lang))}">{E(display_name(x["name"]))}</a></li>' for x in bars) + "</ul></section>")
            # источники
            notes = [] if s.get("addr") else [t["no_numbers"]]
            if s["src"] == ["osm"]: notes.append(t["only_osm"])
            if s["src"] == ["ine"]: notes.append(t["only_ine"])
            if s.get("diverge"): notes.append(t["diverge"])
            if any("?" in n for n in s["ine_names"]): notes.append(t["mojibake"])
            names = []
            if s["ine_names"]:
                names.append(f'<li><b>{t["in_ine"]}:</b> {E("; ".join(s["ine_names"]))} <span class="muted">(INE — Vías Paraguay 2022, {SRC_DATE["ine_vias"] if lang == "ru" else SRC_DATE_ES["ine_vias"]}; Decreto 4064/2015)</span></li>')
            if s["osm_names"]:
                names.append(f'<li><b>{t["in_osm"]}:</b> {E("; ".join(s["osm_names"]))} <span class="muted">(© OpenStreetMap contributors, ODbL; {SRC_DATE["osm"] if lang == "ru" else SRC_DATE_ES["osm"]})</span></li>')
            if s.get("addr"):
                notes.insert(0, t["addr_txt"].format(n=s["addr"]["n"], a=s["addr"]["min"], b=s["addr"]["max"]))
            src = (f'<section class="card sources" id="fuentes"><h2>{t["src_h"]}</h2><h3>{t["names_h"]}</h3><ul>{"".join(names)}</ul>'
                   + "".join(f'<p class="muted">{x}</p>' for x in notes) + f'<p class="muted">{t["street_disclaimer"]}</p></section>')
            facts = dl([(t["length"], km(s.get("len_m"), lang)), (t["barrio_lbl"], fmt(len(bars), lang) if bars else None),
                        (t["cross_h"], fmt(len(cross), lang) if cross else None), (t["objects_h"], fmt(len(objs), lang) if objs else None)])
            geo = {"type": "Feature", "geometry": {"type": "MultiLineString", "coordinates": s["coords"]}, "properties": {}}
            aside = map_card(lang, ps, mm_key, f'<path d="{s["mm"]}" class="mm-line"/>', geo, s["bbox"],
                             'q=' + quote(f'{s["name"]}, {dist["name"]}'), facts)
            kicker = t["kicker_street"].format(city=E(city_nm))
            body = f'''<div class="layout terr">
  {crumbs(ps, [(t["streets"], rel(ps, slug(f"c:{city}:calles", lang))), (E(s["name"]), None)])}
  <header class="terr-head"><p class="kicker">{kicker}</p><h1 class="page-h1">{E(s["name"])}</h1>{sub}<p class="lead">{lead}</p></header>
  <div class="terr-grid"><div class="terr-main">{ob}{cr}{br}{src}</div><aside class="terr-aside">{aside}{ad_slot(lang)}</aside></div>
</div>'''
            if lang == "ru":
                title = f'{s["name"]} — улица в {city_prep}: объекты, перекрёстки, барио'
                desc = f'{s["name"]}, {city_nm}: ' + (f'{len(objs)} объектов, ' if objs else "") + f'{len(cross)} перекрёстков' + (f', барио {bars[0]["name"]}' if bars else "") + ". Карта и источники."
            else:
                title = f'{s["name"]}, {dist["name"]}: lugares, cruces y barrios'
                desc = f'Calle {s["name"]} en {dist["name"]}: ' + (f'{len(objs)} lugares, ' if objs else "") + f'{len(cross)} cruces' + (f', barrio {bars[0]["name"]}' if bars else "") + ". Mapa y fuentes."
            place = {"@context": "https://schema.org", "@type": "Place", "name": s["name"], "url": f"{DOMAIN}/{lang}/{ps[:-10]}",
                     "geo": {"@type": "GeoCoordinates", "latitude": s["lat"], "longitude": s["lon"]},
                     "containedInPlace": {"@type": "City", "name": dist["name"]}}
            page(f"c:{city}:s:{s['id']}", lang, E(title), E(desc), body,
                 [place, bc_schema([(t["streets"], f"/{lang}/{slug(f'c:{city}:calles', lang)[:-10]}"), (s["name"], f"/{lang}/{ps[:-10]}")])],
                 nav_active="obekty", quiet=True, head_extra='<script defer src="{up}../assets/js/terr-map.js"></script>\n')
            count += 1

        # ---------- рубрики: обзор
        ps = slug(f"c:{city}:lugares", lang)
        cards = "".join(f'<a class="hub-card" href="{rel(ps, slug(f"c:{city}:r:{r}", lang))}"><span><h3>{rub_label(r, lang)}</h3>'
                        f'<p>{fmt(len(by_rub[r]), lang)} {t["objects_n"]}</p></span></a>' for r in RUB_ORDER if by_rub.get(r))
        title = t["places_title"].format(city=city_gen, n=len(O), r=len(by_rub))
        body = (f'<div class="layout">{crumbs(ps, [(t["places"], None)])}<h1 class="page-h1">{E(title)}</h1>'
                f'<p class="lead">{t["places_lead"].format(n=fmt(len(O), lang), r=len(by_rub))}</p><div class="hub-grid">{cards}</div>'
                f'<p><a href="{rel(ps, slug(f"c:{city}:calles", lang))}">{t["city_streets_link"].format(city=city_gen)}</a></p>'
                + (f'<p><a href="{rel(ps, slug("c:asuncion:patrimonio", lang))}">{t["pat_link"]}</a></p>' if city == "asuncion" and os.path.exists(PAT_FILE) else "")
                + f'<p><a href="{rel(ps, slug("immigrantam", lang))}">{t["immig_link"]}</a></p>'
                + f'<p class="muted">{t["obj_disclaimer"]}</p></div>')
        page(f"c:{city}:lugares", lang, E(title), E(t["places_desc"].format(city=city_gen, n=len(O), r=len(by_rub))), body,
             bc_schema([(t["places"], f"/{lang}/{ps[:-10]}")]), nav_active="obekty", quiet=True)
        count += 1

        # ---------- рубрика: список
        for r, lst in by_rub.items():
            ps = slug(f"c:{city}:r:{r}", lang)
            rows = []
            for o in sorted(lst, key=lambda o: o["name"].lower()):
                bn = recs[o["barrio"]]["name"] if o.get("barrio") in recs else ""
                srcs = ", ".join(dict.fromkeys(SRC[s["src"]][lang] for s in o["sources"]))
                rows.append(f'<li><a href="{rel(ps, slug(f"c:{city}:o:{o["id"]}", lang))}">{E(o["name"])}</a> '
                            f'<span class="muted">{ldesc(o, S, lang) or t["no_street"]}{" · " + E(display_name(bn)) if bn else ""} · {srcs}</span></li>')
            cu = census.get(r)
            inc = f'<p class="muted">{t["rub_incomplete"].format(n=fmt(cu, lang))}</p>' if cu else ""
            srcs_all = ", ".join(dict.fromkeys(SRC[s["src"]][lang] for o in lst for s in o["sources"]))
            title = t["rub_title"].format(rub=rub_label(r, lang), city=city_nm)
            karta = slug("karta", lang)
            mlat = sorted(o["lat"] for o in lst)[len(lst) // 2]; mlon = sorted(o["lon"] for o in lst)[len(lst) // 2]   # медиана — центр скопления
            body = (f'<div class="layout">{crumbs(ps, [(t["places"], rel(ps, slug(f"c:{city}:lugares", lang))), (rub_label(r, lang), None)])}'
                    f'<h1 class="page-h1">{E(title)}</h1><p class="lead">{t["rub_lead"].format(n=fmt(len(lst), lang), rub=rub_label(r, lang), city=E(city_nm))}</p>{inc}'
                    f'<p><a href="{rel(ps, karta)}?t={dcode}&amp;rb={r}#map=14/{mlat}/{mlon}">{t["on_map"]} →</a></p>'
                    f'<ul class="list-rows">{"".join(rows)}</ul><p class="muted">{t["obj_disclaimer"]}</p></div>')
            page(f"c:{city}:r:{r}", lang, E(f"{title} — Paraguay Map"), E(t["rub_desc"].format(rub=rub_label(r, lang), city=city_nm, n=len(lst), src=srcs_all)), body,
                 bc_schema([(t["places"], f"/{lang}/{slug(f'c:{city}:lugares', lang)[:-10]}"), (rub_label(r, lang), f"/{lang}/{ps[:-10]}")]),
                 nav_active="obekty", quiet=True)
            count += 1

        # ---------- страницы объектов
        for o in O:
            ps = slug(f"c:{city}:o:{o['id']}", lang)
            rl = rub_label(o["rubric"], lang)
            st = S[o["street"]] if o.get("street") is not None else None
            bar = recs.get(o.get("barrio")) if o.get("barrio") else None
            where = ldesc(o, S, lang)
            # вводный абзац
            if lang == "ru":
                lead = f'{E(o["name"])} — {rl.lower()} в {E(city_prep)}' + (f', барио {E(display_name(bar["name"]))}' if bar else "") + "."
                if where:
                    lead += f" Где искать: {where}."
                if o["landmarks"]:
                    lead += " Рядом: " + join_names([f'{E(O[l["id"]]["name"])} ({l["m"]} м)' for l in o["landmarks"]], lang) + "."
            else:
                lead = f'{E(o["name"])}: {rl.lower()} en {E(city_nm)}' + (f', barrio {E(display_name(bar["name"]))}' if bar else "") + "."
                if where:
                    lead += f" Ubicación: {where}."
                if o["landmarks"]:
                    lead += " Cerca: " + join_names([f'{E(O[l["id"]]["name"])} ({l["m"]} m)' for l in o["landmarks"]], lang) + "."
            alt = list(dict.fromkeys(s["name"] for s in o["sources"] if s["name"].lower() != o["name"].lower()))
            sub = f'<p class="alt-name">{E(" · ".join(alt[:4]))}</p>' if alt else ""
            # где находится
            rows = []
            if where:
                rows.append((t["nearest_cross"] if o.get("cross") else t["street"], where))
            if st:
                rows.append((t["street"], f'<a href="{rel(ps, slug(f"c:{city}:s:{st["id"]}", lang))}">{E(st["name"])}</a>'))
            if bar:
                rows.append((t["barrio"], f'<a href="{rel(ps, slug(f"t:{bar["code"]}", lang))}">{E(display_name(bar["name"]))}</a>'))
            for i in o["info"]:
                if i.get("addr"):
                    rows.append((f'{t["address_src"]} ({SRC[i["src"]][lang]})', E(i["addr"])))
            rows.append((t["coords"], f'{o["lat"]}, {o["lon"]}'))
            wh = (f'<section class="card" id="ubicacion"><h2>{t["where_h"]}</h2><div class="table-wrap"><table class="kv kv-text">'
                  + "".join(f"<tr><th scope='row'>{a}</th><td>{b}</td></tr>" for a, b in rows) + "</table></div>"
                  + ("" if any(re.search(r"\d", i.get("addr", "")) for i in o["info"]) else f'<p class="muted">{t["no_numbers"]}</p>') + "</section>")
            # контакты
            crow = []
            for i in o["info"]:
                sn = SRC[i["src"]][lang] + (f', {t["updated"]} {i["updated"]}' if i.get("updated") else "")
                if i.get("phone"):
                    crow.append((t["phone"], f'{E(i["phone"])} <span class="muted">({sn})</span>'))
                if i.get("website"):
                    w = i["website"] if i["website"].startswith("http") else "https://" + i["website"]
                    crow.append((t["website"], f'<a href="{E(w)}" rel="nofollow noopener" target="_blank">{E(re.sub(r"^https?://(www\\.)?", "", i["website"]).rstrip("/"))}</a> <span class="muted">({sn})</span>'))
                if i.get("opening_hours"):
                    crow.append((t["hours"], f'<code>{E(i["opening_hours"])}</code> <span class="muted">({sn})</span>'))
            ct = ""
            if crow:
                ct = (f'<section class="card" id="contacto"><h2>{t["contacts_h"]}</h2><div class="table-wrap"><table class="kv kv-text">'
                      + "".join(f"<tr><th scope='row'>{a}</th><td>{b}</td></tr>" for a, b in crow) + f'</table></div><p class="muted">{t["contacts_note"]}</p></section>')
            # как добраться
            if o["stops"]:
                sl = "".join(f'<li>{E(x["name"]) if x["name"] and not ROUTE_LIST.match(x["name"]) else t["stop_noname"]} <span class="muted">· {x["m"]} {t["m"]}'
                             + (f' · {t["lines"]}: {E(", ".join(x["lines"]))}' if x.get("lines") else "") + '</span></li>' for x in o["stops"])
                tr = f'<h3>{t["stops"]}</h3><ul class="near">{sl}</ul>'
                if any(x.get("lines") for x in o["stops"]):
                    tr += f'<p class="muted">{t["lines_note"]}</p>'
            else:
                tr = f'<p class="muted">{t["stops_none"]}</p>'
            tr = (f'<section class="card" id="como-llegar"><h2>{t["transit_h"]}</h2>{tr}'
                  + ("" if any(x.get("lines") for x in o["stops"]) else f'<p class="muted">{t["no_lines_a"] if dist["zone"] == "A" else t["no_routes"]}</p>') + "</section>")
            # рядом
            lm = ""
            if o["landmarks"]:
                lm = f'<h3>{t["landmarks"]}</h3><ul class="near">' + "".join(
                    f'<li><a href="{rel(ps, slug(f"c:{city}:o:{l["id"]}", lang))}">{E(O[l["id"]]["name"])}</a> <span class="muted">{rub_label(O[l["id"]]["rubric"], lang)} · {l["m"]} {t["m"]}</span></li>'
                    for l in o["landmarks"]) + "</ul>"
            nr = ""
            if o["near"]:
                nr = f'<h3>{t["infra"]}</h3><div class="stats">' + "".join(
                    f'<div class="stat"><b>{fmt(v, lang)}</b><span>{rub_label(r, lang)}</span></div>'
                    for r, v in sorted(o["near"].items(), key=lambda kv: -kv[1])[:6]) + "</div>"
            near = f'<section class="card" id="cerca"><h2>{t["near_h"]}</h2>{lm}{nr}</section>' if (lm or nr) else ""
            # источники
            sl = []
            for s in o["sources"]:
                lic = SRC[s["src"]]["lic"]
                if s["src"] == "osm":
                    m = re.match(r"osm:([nwr])(\d+)$", s["id"])
                    link = f' — <a href="https://www.openstreetmap.org/{ {"n": "node", "w": "way", "r": "relation"}[m.group(1)] }/{m.group(2)}" rel="nofollow">OSM</a>' if m else ""
                    dt = SRC_DATE["osm"] if lang == "ru" else SRC_DATE_ES["osm"]
                elif s["src"] == "ov":
                    link = ""; dt = SRC_DATE["ov"] if lang == "ru" else SRC_DATE_ES["ov"]
                else:
                    link = ""; dt = SRC_DATE["ine_poi"] if lang == "ru" else SRC_DATE_ES["ine_poi"]
                extra = ""
                ie = next((i for i in o["info"] if i["src"] == "ine"), None) if s["src"] == "ine" else None
                if ie:
                    bits = []
                    if ie.get("type"): bits.append(f'{t["type_"]}: {E(ie["type"])}')
                    if ie.get("sector"): bits.append(f'{t["sector"]}: {t["private"] if "priv" in ie["sector"].lower() else t["public"]}')
                    extra = " · " + ", ".join(bits) if bits else ""
                elif s.get("type"):
                    extra = f' · {t["type_"]}: <code>{E(s["type"])}</code>'
                sl.append(f'<li><b>{SRC[s["src"]][lang]}:</b> {E(s["name"])}{extra}{link} <span class="muted">({lic}; {dt})</span></li>')
            nsrc = len({s["src"] for s in o["sources"]})
            src = (f'<section class="card sources" id="fuentes"><h2>{t["src_h"]}</h2><h3>{t["sources_list"]}</h3><ul>{"".join(sl)}</ul>'
                   f'<p class="badge-src {"multi" if nsrc > 1 else "single"}">{t["multi_src"] if nsrc > 1 else t["single_src"]}</p>'
                   f'<p class="muted">{t["obj_disclaimer"]}</p></section>')
            geo = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [o["lon"], o["lat"]]}, "properties": {"rubric": o["rubric"]}}
            d_ = 0.004
            facts = dl([(t["barrio"], E(display_name(bar["name"])) if bar else None), (t["street"], E(st["name"]) if st else None)])
            aside = map_card(lang, ps, mm_key, f'<circle cx="{o["mm"][0]}" cy="{o["mm"][1]}" r="4" class="mm-pt"/>', geo,
                             [o["lon"] - d_, o["lat"] - d_, o["lon"] + d_, o["lat"] + d_],
                             f'll={o["lon"]},{o["lat"]}&amp;n=' + quote(o["name"]), facts)
            kicker = t["kicker_obj"].format(rub=rl, city=E(city_nm))
            body = f'''<div class="layout terr">
  {crumbs(ps, [(t["places"], rel(ps, slug(f"c:{city}:lugares", lang))), (rl, rel(ps, slug(f"c:{city}:r:{o['rubric']}", lang))), (E(o["name"]), None)])}
  <header class="terr-head"><p class="kicker">{kicker}</p><h1 class="page-h1">{E(o["name"])}</h1>{sub}<p class="lead">{lead}</p></header>
  <div class="terr-grid"><div class="terr-main">{wh}{ct}{tr}{near}{src}</div><aside class="terr-aside">{aside}{ad_slot(lang)}</aside></div>
</div>'''
            if lang == "ru":
                title = f'{o["name"]} — {rl.lower()}, {city_nm}' + (f', {st["name"]}' if st else "")
                desc = f'{o["name"]} ({rl.lower()}) в {city_prep}' + (f": {re.sub('<[^>]+>', '', where)}" if where else "") + ". Как найти, остановки рядом, источники данных."
            else:
                title = f'{o["name"]} — {rl}, {dist["name"]}' + (f', {st["name"]}' if st else "")
                desc = f'{o["name"]} ({rl.lower()}) en {dist["name"]}' + (f": {re.sub('<[^>]+>', '', where)}" if where else "") + ". Cómo llegar, paradas cercanas y fuentes."
            ld = {"@context": "https://schema.org", "@type": RUB[o["rubric"]][3], "name": o["name"], "url": f"{DOMAIN}/{lang}/{ps[:-10]}",
                  "geo": {"@type": "GeoCoordinates", "latitude": o["lat"], "longitude": o["lon"]},
                  "containedInPlace": {"@type": "City", "name": dist["name"]}}
            osm_info = next((i for i in o["info"] if i["src"] == "osm"), {})
            if osm_info.get("addr"):
                ld["address"] = {"@type": "PostalAddress", "streetAddress": osm_info["addr"], "addressLocality": dist["name"], "addressCountry": "PY"}
            if osm_info.get("phone"):
                ld["telephone"] = osm_info["phone"]
            page(f"c:{city}:o:{o['id']}", lang, E(title), E(desc), body,
                 [ld, bc_schema([(t["places"], f"/{lang}/{slug(f'c:{city}:lugares', lang)[:-10]}"),
                                 (rl, f"/{lang}/{slug(f'c:{city}:r:{o['rubric']}', lang)[:-10]}"), (o["name"], f"/{lang}/{ps[:-10]}")])],
                 nav_active="obekty", quiet=True, head_extra='<script defer src="{up}../assets/js/terr-map.js"></script>\n')
            count += 1
    return count

# ------------------------------------------------------------------ наследие Асунсьона (этап 5)
def fdate(d, lang):
    p = d.split("-")
    return ".".join(reversed(p)) if lang == "ru" else "/".join(reversed(p))

def build_patrimonio(d, recs):
    P = json.load(open(PAT_FILE, encoding="utf-8"))
    S = d["streets"]; meta = d["meta"]
    dcode = meta["districts"][0]; dist = recs[dcode]; mm_key = meta["map_key"]
    # ближайший перекрёсток — по точкам пересечений улиц города
    import math
    cr = [(S[i]["name"], S[int(j)]["name"], pt) for i, s in enumerate(S) for j, pt in s["cross"] if i < int(j)]
    def dist_m(a, b):
        return math.hypot((a[0] - b[0]) * 100800, (a[1] - b[1]) * 111000)
    def near_cross(lon, lat):
        best = min(cr, key=lambda c: dist_m(c[2], (lon, lat)))
        return best[0], best[1], round(dist_m(best[2], (lon, lat)))
    obj_pts = [(o, o["lon"], o["lat"]) for o in d["objects"]]
    # мини-карта: проекция как у объектов (по соседнему объекту — линейная интерполяция по 2 опорным)
    import numpy as np
    A = np.array([[o["lon"], o["lat"], 1] for o in d["objects"]]); X = np.array([o["mm"][0] for o in d["objects"]]); Y = np.array([o["mm"][1] for o in d["objects"]])
    cx, *_ = np.linalg.lstsq(A, X, rcond=None); cy, *_ = np.linalg.lstsq(A, Y, rcond=None)
    def mm(lon, lat):
        return round(cx[0] * lon + cx[1] * lat + cx[2], 1), round(cy[0] * lon + cy[1] * lat + cy[2], 1)
    n = 0
    for lang in LANGS:
        t = T[lang]
        ps = slug("c:asuncion:patrimonio", lang)
        dist_slug = slug(f"t:{dcode}", lang)
        secs = []
        pts = [x for x in P["items"] if x.get("loc")]
        for grp, h in (("centro", t["pat_centro"]), ("decl", t["pat_decl"]), ("osm", t["pat_osm"])):
            items = [x for x in P["items"] if x["group"] == grp]
            lis = []
            for x in items:
                st = []
                if "snc2014" in x["status"]:
                    st.append(f'{t["pat_st_snc2014"]} — <a href="{P["sources"]["snc2014"]["url"]}" rel="nofollow noopener" target="_blank">{t["pat_doc"]}</a>')
                if "decl" in x["status"]:
                    st.append(f'{t["pat_st_decl"].format(d=fdate(x["decl"]["date"], lang))} — <a href="{E(x["decl"]["url"])}" rel="nofollow noopener" target="_blank">{t["pat_doc"]}</a>')
                if "osm_heritage" in x["status"]:
                    st.append(t["pat_st_osm"])
                rows = "".join(f"<li>{v}</li>" for v in st)
                if x.get("addr"):
                    rows += f'<li>{t["pat_addr"]}: {E(x["addr"])}</li>'
                if x.get("loc"):
                    a, b2, m = near_cross(x["lon"], x["lat"])
                    w = (t["landmark_cross_esq"] if m <= 35 else t["landmark_cross_casi"]).format(a=E(a), b=E(b2), m=m) if m <= 150 else t["coords"]
                    near = sorted(((o, dist_m((ol, la), (x["lon"], x["lat"]))) for o, ol, la in obj_pts), key=lambda z: z[1])[:2]
                    nl = ", ".join(f'<a href="{rel(ps, slug(f"c:asuncion:o:{o["id"]}", lang))}">{E(o["name"])}</a> ({round(dd)} {t["m"]})' for o, dd in near if dd <= 300)
                    loc = t["pat_loc_osm"] if x["loc"] == "osm" else t["pat_loc_approx"]
                    osm = f' · <a href="https://www.openstreetmap.org/{x["osm"]}" rel="nofollow">OSM</a>' if x.get("osm") else ""
                    wd = f' · <a href="https://www.wikidata.org/wiki/{x["wikidata"]}" rel="nofollow">Wikidata</a>' if x.get("wikidata") else ""
                    rows += f'<li>{w} <span class="muted">({loc}; {x["lat"]}, {x["lon"]}{osm}{wd})</span></li>'
                    if nl:
                        rows += f'<li><span class="muted">{t["pat_near"]}:</span> {nl}</li>'
                else:
                    rows += f'<li class="muted">{t["pat_loc_none"]}</li>'
                lis.append(f'<li id="{x["id"]}"><b>{E(x["name"])}</b><ul class="near">{rows}</ul></li>')
            secs.append(f'<section class="card"><h2>{h} <span class="count">{len(items)}</span></h2><ul class="list-rows">{"".join(lis)}</ul></section>')
        za = []
        for z in P.get("zona_a", []):
            zc = next((c for c in CITIES if c == z["district"]), None)
            zd = city_data(zc) if zc else None
            zl = f' · <a href="{rel(ps, slug(f"t:{zd["meta"]["districts"][0]}", lang))}">{E(display_name(recs[zd["meta"]["districts"][0]]["name"]))}</a>' if zd else ""
            za.append(f'<li><b>{E(z["name"])}</b>{zl} <span class="muted">· {t["pat_st_decl"].format(d=fdate(z["decl"]["date"], lang))} — <a href="{E(z["decl"]["url"])}" rel="nofollow noopener" target="_blank">{t["pat_doc"]}</a></span></li>')
        if za:
            secs.append(f'<section class="card"><h2>{t["pat_zona"]}</h2><ul class="list-rows">{"".join(za)}</ul></section>')
        geo = {"type": "FeatureCollection", "features": [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [x["lon"], x["lat"]]}, "properties": {}} for x in pts]}
        lons = [x["lon"] for x in pts]; lats = [x["lat"] for x in pts]
        svg = "".join(f'<circle cx="{mm(x["lon"], x["lat"])[0]}" cy="{mm(x["lon"], x["lat"])[1]}" r="3" class="mm-pt"/>' for x in pts)
        aside = map_card(lang, ps, mm_key, svg, geo, [min(lons) - .003, min(lats) - .003, max(lons) + .003, max(lats) + .003],
                         f't={dcode}#map=15/-25.2815/-57.6345')
        crumbs = breadcrumbs([(t["country"], rel(ps, slug("territorii", lang))),
                              (display_name(dist["name"]), rel(ps, dist_slug)), (t["places"], rel(ps, slug("c:asuncion:lugares", lang))), (t["pat_h1"], None)])
        body = f'''<div class="layout terr">
  {crumbs}
  <header class="terr-head"><h1 class="page-h1">{t["pat_h1"]}</h1><p class="lead">{t["pat_lead"]}</p></header>
  <div class="terr-grid"><div class="terr-main">{"".join(secs)}<p class="muted">{t["pat_note"]}</p></div><aside class="terr-aside">{aside}{ad_slot(lang)}</aside></div>
</div>'''
        page("c:asuncion:patrimonio", lang, E(t["pat_title"]), E(t["pat_desc"]), body,
             schema_breadcrumb([(t["country"], f"/{lang}/territorios/"), (dist["name"], f"/{lang}/{dist_slug[:-10]}"), (t["pat_h1"], f"/{lang}/{ps[:-10]}")]),
             nav_active="obekty", quiet=True, head_extra='<script defer src="{up}../assets/js/terr-map.js"></script>\n')
        n += 1
    return n

# ------------------------------------------------------------------ блоки для страниц территорий
def district_streets(code, recs):
    """Для страницы дистрикта: [(название, page_id)] — если у города есть свои страницы улиц."""
    for city in CITIES:
        d = city_data(city)
        if d and code in d["meta"]["districts"]:
            return city, sorted([(s["name"], f"c:{city}:s:{s['id']}") for s in d["streets"]], key=lambda x: x[0].lower())
    return None, None

def barrio_block(code, lang, ps):
    for city in CITIES:
        d = city_data(city)
        if not d or code[:4] not in d["meta"]["districts"]:
            continue
        t = T[lang]
        S = [s for s in d["streets"] if code in s["barrios"]]
        O = [o for o in d["objects"] if o.get("barrio") == code]
        if not S and not O:
            return ""
        out = f'<section class="card" id="calles-lugares"><h2>{t["barrio_block_h"]}</h2>'
        if S:
            out += f'<h3>{t["barrio_streets"]} <span class="muted">{len(S)}</span></h3><ul class="cols">' + "".join(
                f'<li><a href="{rel(ps, slug(f"c:{city}:s:{s["id"]}", lang))}">{E(s["name"])}</a></li>' for s in sorted(S, key=lambda s: s["name"].lower())) + "</ul>"
        if O:
            g = defaultdict(list)
            for o in O:
                g[o["rubric"]].append(o)
            out += f'<h3>{t["barrio_objects"]} <span class="muted">{len(O)}</span></h3><ul class="near">' + "".join(
                f'<li><span class="muted">{rub_label(r, lang)}:</span> ' + ", ".join(
                    f'<a href="{rel(ps, slug(f"c:{city}:o:{o["id"]}", lang))}">{E(o["name"])}</a>' for o in sorted(g[r], key=lambda o: o["name"].lower())) + "</li>"
                for r in RUB_ORDER if r in g) + "</ul>"
        return out + f'<p class="muted">{t["disclaimer_short"]}</p></section>'
    return ""
