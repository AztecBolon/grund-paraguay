#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Раздел «Транспорт» / «Transporte», RU + ES (21.10.2026).

Данные — data/transporte.json (pipeline/prepare_site_transporte.py): посты миграционного контроля DNM (весь список,
вручную, data/curation/transporte.json), аэропорты и аэродромы, автовокзалы, паромные переправы и ЖД — из OSM.

Адреса:
  /ru/transport/                         хаб                      /es/transporte/
  /ru/transport/<вид>/                   список вида              /es/transporte/<tipo>/
  /ru/transport/<вид>/<объект>/          страница объекта         /es/transporte/<tipo>/<objeto>/
У аэродромов класса «otros» (взлётки эстансий и т.п.) и у ЖД своей страницы нет — они в списке вида.
Карта: тот же набор пишется в site/search/transporte.geojson (слой «tr» в map-core.js и поиск в karta.js).
Правила: часы, адреса и названия постов — как в источнике (по-испански), с датой; точка — объект OSM или
приблизительно (центр населённого пункта по OSM), так и подписано.
"""
import json, math, os, html
from urllib.parse import quote
from build import LANGS, DOMAIN, ROOT, page, register, slug, rel, pretty, breadcrumbs, schema_breadcrumb, icon

E = html.escape
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "transporte.json")

BASE = {"ru": "transport/", "es": "transporte/"}
KINDS = {  # вид: (slug ru, slug es, иконка, цвет на карте)
    "aeropuerto": ("aeroporty", "aeropuertos", "plane", "#2B59C3"),
    "frontera":   ("pogranperekhody", "pasos-fronterizos", "border", "#B23A48"),
    "terminal":   ("avtovokzaly", "terminales", "bus", "#0E8A9A"),
    "balsa":      ("paromy", "balsas", "ferry", "#1C7C9C"),
    "tren":       ("zheleznaya-doroga", "ferrocarril", "train", "#7B5E3B"),
}
KIND_ORDER = list(KINDS)
CLS_ORDER = ["intl", "control", "codigo", "otros"]
NEAR_KM = 30

T = {
"ru": dict(
    country="Парагвай", hub="Транспорт",
    hub_title="Транспорт Парагвая: аэропорты, погранпереходы, автовокзалы, паромы и поезд",
    hub_desc="Аэропорты, все пункты пограничного контроля, автовокзалы, паромные переправы и железная дорога Парагвая — на карте, с часами работы и источником у каждой записи.",
    hub_lead="Как попасть в Парагвай и передвигаться между городами: аэропорты и аэродромы, пункты пограничного контроля, междугородние автовокзалы, паромные переправы через Парану и Парагвай, единственный пассажирский поезд. Часы и адреса постов — как их публикует миграционная служба, остальное — по OpenStreetMap. Это справочник, а не официальный источник: перед поездкой уточняйте.",
    kinds={
        "aeropuerto": ("Аэропорты и аэродромы", "Международные аэропорты, аэропорты с пограничным контролем по запросу и аэродромы."),
        "frontera": ("Погранпереходы", "Все пункты миграционного контроля по списку DNM: мосты, речные переправы, аэропорты, поезд."),
        "terminal": ("Автовокзалы", "Междугородние автовокзалы по OpenStreetMap."),
        "balsa": ("Паромные переправы", "Паромы и лодки через Парану и Парагвай — в Аргентину, Бразилию и внутри страны."),
        "tren": ("Железная дорога", "Поезд Энкарнасьон — Посадас: единственное пассажирское ЖД-сообщение."),
    },
    kind_one={"aeropuerto": "Аэропорт", "frontera": "Пункт пограничного контроля", "terminal": "Автовокзал", "balsa": "Паромная переправа", "tren": "ЖД-станция"},
    kind_lead={
        "aeropuerto": "Аэропорты и аэродромы Парагвая по OpenStreetMap. Класс — по списку пунктов пограничного контроля DNM: в трёх аэропортах контроль работает круглосуточно, ещё в четырёх — «по запросу». Остальные — аэродромы с кодом IATA или ICAO и небольшие взлётные полосы (в основном частные, у эстансий). О регулярных рейсах этот список не говорит: расписание смотрите у авиакомпаний.",
        "frontera": "Все {n} пунктов миграционного контроля из списка Dirección Nacional de Migraciones (страница обновлена {d}): мосты и дороги, речные переправы, аэропорты и поезд. Часы и адреса — как на сайте DNM. {k} из них DNM отмечает как временно закрытые — в основном речные посты на Паране.",
        "terminal": "Междугородние автовокзалы по OpenStreetMap: объекты amenity=bus_station, в названии которых есть «terminal» или «estación de buses». Остановки и базы городских линий сюда не входят. Расписаний у нас нет, кроме опубликованного муниципалитетом Энкарнасьона.",
        "balsa": "Паромные и лодочные переправы по OpenStreetMap. Если рядом (до 3 км) есть пост миграционного контроля DNM, переправа связана с ним — там часы и статус поста. Расписаний и цен открытые данные не содержат.",
        "tren": "Пассажирский поезд в Парагвае один — международный Энкарнасьон — Посадас (Аргентина) через мост Сан-Роке-Гонсалес. В 2026 году его несколько раз приостанавливали. Других регулярных пассажирских поездов мы в открытых источниках не нашли (проверено 21.10.2026). Линии железной дороги на карте — по OpenStreetMap, по большинству из них пассажиры не ездят.",
    },
    cls={"intl": "Международные аэропорты", "control": "Пограничный контроль по запросу", "codigo": "Аэродромы с кодом IATA / ICAO", "otros": "Прочие аэродромы и взлётные полосы"},
    cls_one={"intl": "международный аэропорт, пограничный контроль 24 часа", "control": "аэропорт, пограничный контроль по запросу", "codigo": "аэродром с кодом IATA / ICAO", "otros": "аэродром"},
    tipo={"Aéreo": "воздушный", "Fluvial": "речной", "Terrestre": "наземный", "Ferroviario": "железнодорожный"},
    status_closed="временно закрыт (DNM)", status_open="работает",
    th=dict(name="Название", where="Где", tipo="Тип", lim="Сопредельный пункт", status="Статус", codes="Коды", osm="OSM"),
    f=dict(kind="Тип", cls="Класс", codes="Коды IATA / ICAO", operator="Оператор (OSM)", district="Дистрикт", dpto="Департамент",
           city="Город (по DNM)", dpto_dnm="Департамент (по DNM)", tipo="Тип перехода", lim="Сопредельный пункт", addr="Адрес (как в источнике)",
           hours="Часы работы (как в источнике)", control="Контроль", status="Статус", phone="Телефон (OSM)", web="Сайт (OSM)",
           oh="Часы (OSM)", point="Точка на карте", src="Источник", post="Пограничный контроль", intl="Направление"),
    intl_yes="международная (в другую страну)", intl_no="внутри Парагвая",
    pt_osm="по OpenStreetMap", pt_osm_named="по объекту OpenStreetMap «{n}»", pt_approx="приблизительно — центр населённого пункта «{n}» по OpenStreetMap",
    pt_none="не ставим: место однозначно не установлено", on_map="Показать на карте",
    near_h="Рядом", near_none="В радиусе {k} км других объектов раздела нет.", km="км",
    links_h="Ещё по теме", city_link="Улицы и объекты: {n}", im_fronteras="Иммигрантам: главные погранпереходы", im_transporte="Иммигрантам: автовокзалы и автобусы",
    sched_link="Расписание отправлений с автовокзала Энкарнасьона", all_kind="Все объекты: {n}",
    in_district_h="Транспорт", in_district_more="Весь транспорт Парагвая →",
    notes={
        "tren": "Пограничный контроль поезда — единый аргентино-парагвайский, в Центре границы в Посадасе (так у DNM). По странице муниципалитета Энкарнасьона (08.04.2025) поезд ходит с понедельника по пятницу, 23 рейса в каждую сторону, первый из Энкарнасьона — 6:30, последний — 18:30; по DNM пост работает с понедельника по субботу 07:00–19:00. В июне и июле 2026 года поезд приостанавливали (новости El Territorio и Primera Edición) — проверяйте перед поездкой.",
        "integracion": "С 14.09.2026, по коммюнике смешанной комиссии моста (опубликовано МИД Парагвая 31.08.2026): легковые машины — 07:00–13:00 и только для жителей Сьюдад-дель-Эсте, Президенте-Франко, Эрнандариаса и Фос-ду-Игуасу; нужен документ приграничного жителя. На сайте DNM — режим с 3 августа 2026 года (ниже, как в источнике).",
        "approx": "Точка приблизительная: у DNM координат нет, а в OpenStreetMap пост не отмечен. Поставлена в центр населённого пункта.",
        "outside": "DNM указывает город Санта-Элена (Бразилия): пост работает на бразильском берегу. На карте точка — пристань Пуэрто-Индио на парагвайском берегу.",
        "intra": "Внутренний пост DNM (intrafrontera), не на самой границе.",
    },
    disclaimer="Справочник не официальный. Часы, адреса и статус постов могут измениться — уточняйте у DNM, перевозчика или аэропорта перед поездкой.",
    osm_note="Данные OpenStreetMap на {d} (© OpenStreetMap contributors, ODbL).",
    items_w=("объект", "объекта", "объектов"),
),
"es": dict(
    country="Paraguay", hub="Transporte",
    hub_title="Transporte en Paraguay: aeropuertos, pasos fronterizos, terminales, balsas y tren",
    hub_desc="Aeropuertos, todos los puestos de control migratorio, terminales de ómnibus, balsas y ferrocarril del Paraguay, en el mapa, con horario y fuente de cada dato.",
    hub_lead="Cómo llegar al Paraguay y moverse entre ciudades: aeropuertos y aeródromos, puestos de control migratorio, terminales de larga distancia, balsas sobre los ríos Paraná y Paraguay y el único tren de pasajeros. Horarios y direcciones de los puestos, tal como los publica Migraciones; el resto, según OpenStreetMap. Es una guía, no una fuente oficial: confirmá antes de viajar.",
    kinds={
        "aeropuerto": ("Aeropuertos y aeródromos", "Aeropuertos internacionales, aeropuertos con control migratorio según requerimiento y aeródromos."),
        "frontera": ("Pasos fronterizos", "Todos los puestos de control migratorio según la DNM: puentes, pasos fluviales, aeropuertos y tren."),
        "terminal": ("Terminales de ómnibus", "Terminales de larga distancia según OpenStreetMap."),
        "balsa": ("Balsas y pasos fluviales", "Balsas y lanchas sobre el Paraná y el Paraguay: hacia Argentina, Brasil y dentro del país."),
        "tren": ("Ferrocarril", "Tren Encarnación–Posadas: el único servicio ferroviario de pasajeros."),
    },
    kind_one={"aeropuerto": "Aeropuerto", "frontera": "Puesto de control migratorio", "terminal": "Terminal de ómnibus", "balsa": "Balsa / paso fluvial", "tren": "Estación de tren"},
    kind_lead={
        "aeropuerto": "Aeropuertos y aeródromos del Paraguay según OpenStreetMap. La clase sale de la lista de puestos de control de la DNM: en tres aeropuertos el control funciona las 24 horas y en otros cuatro, «según requerimiento». El resto son aeródromos con código IATA u OACI y pistas pequeñas (en su mayoría privadas, de estancias). La lista no informa sobre vuelos regulares: consultá a las aerolíneas.",
        "frontera": "Los {n} puestos de control migratorio de la lista de la Dirección Nacional de Migraciones (página actualizada el {d}): puentes y rutas, pasos fluviales, aeropuertos y el tren. Horarios y direcciones tal como figuran en el sitio de la DNM. La DNM marca {k} como inhabilitados temporalmente, sobre todo pasos fluviales del Paraná.",
        "terminal": "Terminales de larga distancia según OpenStreetMap: objetos amenity=bus_station con «terminal» o «estación de buses» en el nombre. No incluye paradas ni bases de líneas urbanas. No tenemos horarios, salvo el publicado por la Municipalidad de Encarnación.",
        "balsa": "Balsas y lanchas según OpenStreetMap. Si a menos de 3 km hay un puesto de control de la DNM, la balsa se vincula a él: allí están el horario y el estado del puesto. Los datos abiertos no incluyen horarios ni tarifas.",
        "tren": "En Paraguay hay un solo tren de pasajeros: el internacional Encarnación–Posadas (Argentina), por el puente San Roque González. En 2026 se suspendió varias veces. No encontramos otros trenes regulares de pasajeros en fuentes abiertas (consultado el 21/10/2026). Las vías del mapa son de OpenStreetMap; por la mayoría no circulan pasajeros.",
    },
    cls={"intl": "Aeropuertos internacionales", "control": "Control migratorio según requerimiento", "codigo": "Aeródromos con código IATA / OACI", "otros": "Otros aeródromos y pistas"},
    cls_one={"intl": "aeropuerto internacional, control migratorio 24 horas", "control": "aeropuerto, control migratorio según requerimiento", "codigo": "aeródromo con código IATA / OACI", "otros": "aeródromo"},
    tipo={"Aéreo": "aéreo", "Fluvial": "fluvial", "Terrestre": "terrestre", "Ferroviario": "ferroviario"},
    status_closed="inhabilitado temporalmente (DNM)", status_open="habilitado",
    th=dict(name="Nombre", where="Dónde", tipo="Tipo", lim="Limítrofe con", status="Estado", codes="Códigos", osm="OSM"),
    f=dict(kind="Tipo", cls="Clase", codes="Códigos IATA / OACI", operator="Operador (OSM)", district="Distrito", dpto="Departamento",
           city="Ciudad (según la DNM)", dpto_dnm="Departamento (según la DNM)", tipo="Tipo de paso", lim="Limítrofe con", addr="Dirección (según la fuente)",
           hours="Horario (según la fuente)", control="Control", status="Estado", phone="Teléfono (OSM)", web="Sitio web (OSM)",
           oh="Horario (OSM)", point="Punto en el mapa", src="Fuente", post="Control migratorio", intl="Destino"),
    intl_yes="internacional (hacia otro país)", intl_no="dentro del Paraguay",
    pt_osm="según OpenStreetMap", pt_osm_named="según el objeto de OpenStreetMap «{n}»", pt_approx="aproximado: centro de la localidad «{n}» según OpenStreetMap",
    pt_none="sin punto: ubicación no confirmada", on_map="Ver en el mapa",
    near_h="Cerca", near_none="No hay otros objetos de la sección a menos de {k} km.", km="km",
    links_h="Más información", city_link="Calles y lugares: {n}", im_fronteras="Para inmigrantes: pasos fronterizos principales", im_transporte="Para inmigrantes: terminales y ómnibus",
    sched_link="Horarios de salida de la terminal de Encarnación", all_kind="Todos: {n}",
    in_district_h="Transporte", in_district_more="Todo el transporte del Paraguay →",
    notes={
        "tren": "El control migratorio del tren es unificado entre Argentina y Paraguay, en el Centro de Fronteras de Posadas (según la DNM). Según la Municipalidad de Encarnación (08/04/2025), el tren funciona de lunes a viernes, 23 frecuencias por sentido; primero desde Encarnación 6:30, último 18:30; según la DNM el puesto atiende de lunes a sábado de 07:00 a 19:00. En junio y julio de 2026 el servicio se suspendió (El Territorio, Primera Edición): confirmá antes de viajar.",
        "integracion": "Desde el 14/09/2026, según el comunicado de la comisión mixta del puente (publicado por el MRE el 31/08/2026): autos particulares de 07:00 a 13:00 y solo para residentes de Ciudad del Este, Presidente Franco, Hernandarias y Foz de Iguazú, con el Documento de Tránsito Vecinal Fronterizo. En el sitio de la DNM figura el régimen desde el 3 de agosto de 2026 (abajo, tal como en la fuente).",
        "approx": "Punto aproximado: la DNM no publica coordenadas y el puesto no figura en OpenStreetMap. Se ubicó en el centro de la localidad.",
        "outside": "La DNM indica la ciudad de Santa Helena (Brasil): el puesto funciona en la orilla brasileña. En el mapa, el punto es el puerto de Puerto Indio, en la orilla paraguaya.",
        "intra": "Puesto interno de la DNM (intrafrontera), no está sobre la frontera.",
    },
    disclaimer="Esta guía no es oficial. Horarios, direcciones y estado de los puestos pueden cambiar: confirmá con la DNM, la empresa o el aeropuerto antes de viajar.",
    osm_note="Datos de OpenStreetMap al {d} (© OpenStreetMap contributors, ODbL).",
    items_w=("objeto", "objetos"),
),
}

_D = None
def load():
    global _D
    if _D is None:
        _D = json.load(open(DATA, encoding="utf-8"))
    return _D

def has_page(x):
    return x["kind"] != "tren" and x.get("cls") != "otros"

def kslug(k, lang):
    return BASE[lang] + (KINDS[k][0] if lang == "ru" else KINDS[k][1]) + "/index.html"

def item_slug(x, lang):
    return kslug(x["kind"], lang)[:-10] + x["id"].split("-", 1)[1] + "/index.html"

def register_all():
    register("transporte", {l: BASE[l] + "index.html" for l in LANGS})
    for k in KINDS:
        register(f"tr:{k}", {l: kslug(k, l) for l in LANGS})
    for x in load()["items"]:
        if has_page(x):
            register(f"tr:o:{x['id']}", {l: item_slug(x, l) for l in LANGS})

def target(x, lang):
    """Страница объекта или (у объектов без своей страницы) список вида."""
    return slug(f"tr:o:{x['id']}", lang) if has_page(x) else slug(f"tr:{x['kind']}", lang)

# ---------------------------------------------------------------- подписи
GENERIC = {"terminal", "terminal de omnibus"}

def dname(code, recs, lang):
    import pages_territorios
    r = recs.get(code)
    if not r:
        return ""
    return r["name_ru"] if lang == "ru" and r.get("name_ru") else pages_territorios.display_name(r["name"])

def disp(x, recs, lang):
    """Название для показа: у безымянных «Terminal de Omnibus» — с дистриктом."""
    n = " ".join(x["name"].split())
    if x["kind"] == "terminal" and n.lower().replace("ó", "o") in GENERIC and x.get("dist"):
        return f"Terminal de Ómnibus — {dname(x['dist'], recs, 'es')}"
    return n

def where(x, recs, lang):
    if not x.get("dist"):
        return E(x.get("city", ""))
    d, dep = x["dist"], x["dist"][:2]
    parts = [dname(d, recs, lang)]
    if dep != "00" and dep in recs:
        parts.append(dname(dep, recs, lang))
    return E(", ".join(p for p in parts if p))

def plural(n, lang, ru, es=("objeto", "objetos")):
    import pages_inmigrantes
    return pages_inmigrantes.plural(n, lang, ru, es)

def dist_km(a, b, c, d):
    k = math.pi / 180
    return math.hypot((c - a) * k * math.cos((b + d) / 2 * k), (d - b) * k) * 6371

def fmt_km(v, lang):
    return (f"{v:.1f}" if v < 10 else f"{v:.0f}").replace(".", ",")   # десятичная запятая — и в RU, и в es-PY

def kind_line(x, lang):
    t = T[lang]
    s = t["kind_one"][x["kind"]]
    if x["kind"] == "aeropuerto":
        s += " · " + t["cls_one"][x["cls"]]
    if x["kind"] == "frontera":
        s += " · " + t["tipo"].get(x["tipo"], x["tipo"])
    return s

# ---------------------------------------------------------------- куски страниц
def point_row(x, ps, lang):
    t = T[lang]
    if not x.get("loc"):
        return f'<span class="muted">{t["pt_none"]}</span>'
    if x["loc"] == "approx":
        how = t["pt_approx"].format(n=E(x.get("osm_name") or ""))
    elif x["kind"] == "frontera" and x.get("osm_name"):
        how = t["pt_osm_named"].format(n=E(x["osm_name"]))
    else:
        how = t["pt_osm"]
    o = x["osm"].split(":")[1]
    osm = f' · <a href="https://www.openstreetmap.org/{ {"n": "node", "w": "way", "r": "relation"}[o[0]]}/{o[1:]}" rel="nofollow">OSM</a>'
    return (f'{x["lat"]}, {x["lon"]} <span class="muted">({how}{osm})</span> · '
            f'<a href="{rel(ps, slug("karta", lang))}?ll={x["lon"]},{x["lat"]}&amp;n={quote(x["name"])}">{t["on_map"]}</a>')

def near_block(x, items, recs, lang, ps):
    t = T[lang]
    if not x.get("loc"):
        return ""
    cand = []
    for y in items:
        if y is x or not y.get("loc") or (y["kind"] == "aeropuerto" and y["cls"] == "otros"):
            continue
        if y.get("osm") == x.get("osm") or x.get("dnm") == y["id"] or y.get("dnm") == x["id"]:
            continue
        d = dist_km(x["lon"], x["lat"], y["lon"], y["lat"])
        if d <= NEAR_KM:
            cand.append((d, y))
    cand.sort(key=lambda z: z[0])
    if not cand:
        return f'<section class="card"><h2>{t["near_h"]}</h2><p class="muted">{t["near_none"].format(k=NEAR_KM)}</p></section>'
    lis = "".join(f'<li><a href="{rel(ps, target(y, lang))}">{E(disp(y, recs, lang))}</a> <span class="muted">· {t["kind_one"][y["kind"]]} · {fmt_km(d, lang)} {t["km"]}</span></li>'
                  for d, y in cand[:6])
    return f'<section class="card"><h2>{t["near_h"]}</h2><ul class="near">{lis}</ul></section>'

def links_block(x, recs, lang, ps):
    import pages_ciudad
    t = T[lang]; lis = []
    for c in pages_ciudad.CITIES:
        d = pages_ciudad.city_data(c)
        if d and x.get("dist") in d["meta"]["districts"]:
            lis.append(f'<li><a href="{rel(ps, slug(f"c:{c}:lugares", lang))}">{t["city_link"].format(n=E(dname(d["meta"]["districts"][0], recs, lang)))}</a></li>')
    if x["kind"] == "frontera":
        lis.append(f'<li><a href="{rel(ps, slug("im:fronteras", lang))}">{t["im_fronteras"]}</a></li>')
    if x["kind"] == "terminal":
        lis.append(f'<li><a href="{rel(ps, slug("im:transporte", lang))}">{t["im_transporte"]}</a></li>')
        if x.get("osm") == "osm:w286069713":   # автовокзал Энкарнасьона — расписание муниципалитета
            lis.append(f'<li><a href="{rel(ps, slug("im:sched-enc", lang))}">{t["sched_link"]}</a></li>')
    lis.append(f'<li><a href="{rel(ps, slug(f"tr:{x["kind"]}", lang))}">{t["all_kind"].format(n=t["kinds"][x["kind"]][0])}</a></li>')
    return f'<section class="card"><h2>{t["links_h"]}</h2><ul class="near">{"".join(lis)}</ul></section>'

def src_html(x, P, lang):
    import pages_inmigrantes
    return pages_inmigrantes.src_line(x.get("src", ["osm"]), P, lang)

def note(text):
    return f'<p class="badge-src single">{text}</p>'

def item_body(x, P, recs, lang, ps, items):
    t = T[lang]; f = t["f"]; rows = []
    by_id = {y["id"]: y for y in items}
    rows.append((f["kind"], E(kind_line(x, lang))))
    tg = x.get("tags", {})
    if tg.get("iata") or tg.get("icao"):
        rows.append((f["codes"], E(" / ".join(v for v in (tg.get("iata"), tg.get("icao")) if v))))
    if x["kind"] == "frontera":
        rows.append((f["city"], E(x["city"])))
        rows.append((f["dpto_dnm"], E(x["dpto"])))
        if x.get("limitrofe"): rows.append((f["lim"], E(x["limitrofe"])))
        if x.get("addr"): rows.append((f["addr"], E(x["addr"])))
        if x.get("control"): rows.append((f["control"], E(x["control"])))
        rows.append((f["hours"], "<br>".join(E(h) for h in x["hours"])))
        st = (f'<b>{t["status_closed"]}</b>' + (f' — {E(x["status_note"])}' if x.get("status_note") else "")) if x.get("status") else t["status_open"]
        rows.append((f["status"], st))
    if x["kind"] == "balsa" and x.get("intl") is not None:
        rows.append((f["intl"], t["intl_yes"] if x["intl"] else t["intl_no"]))
    if x.get("dist") and x["kind"] != "frontera":
        rows.append((f["district"], where(x, recs, lang)))
    if x.get("dist") and x["kind"] == "frontera":
        rows.append((f["district"] + " (INE)", where(x, recs, lang)))
    if tg.get("operator"): rows.append((f["operator"], E(tg["operator"])))
    if tg.get("phone"): rows.append((f["phone"], E(tg["phone"])))
    if tg.get("opening_hours"): rows.append((f["oh"], E(tg["opening_hours"])))
    if tg.get("website"):
        w = tg["website"]
        rows.append((f["web"], f'<a href="{E(w)}" rel="nofollow noopener" target="_blank">{E(w.split("//")[-1].rstrip("/"))}</a>'))
    if x.get("dnm") and x["dnm"] in by_id:
        p = by_id[x["dnm"]]
        st = f' <span class="muted">· {t["status_closed"]}</span>' if p.get("status") else ""
        rows.append((f["post"], f'<a href="{rel(ps, target(p, lang))}">{E(p["name"])}</a>{st}'))
    rows.append((f["point"], point_row(x, ps, lang)))
    rows.append((f["src"], src_html(x, P, lang)))
    notes = ""
    if x.get("note") in t["notes"]: notes += note(t["notes"][x["note"]])
    if x["kind"] == "frontera" and x.get("loc") == "approx": notes += note(t["notes"]["approx"])
    if x.get("id") == "paso-puerto-indio-santa-helena": notes += note(t["notes"]["outside"])
    if x.get("intra"): notes += note(t["notes"]["intra"])
    return (f'<section class="card"><div class="table-wrap"><table class="kv kv-text">'
            + "".join(f"<tr><th scope='row'>{a}</th><td>{b}</td></tr>" for a, b in rows) + f"</table></div>{notes}</section>")

# ---------------------------------------------------------------- списки видов
def kind_main(k, items, P, recs, lang, ps):
    t = T[lang]; th = t["th"]
    xs = [x for x in items if x["kind"] == k]
    a = lambda x: (f'<a href="{rel(ps, target(x, lang))}">{E(disp(x, recs, lang))}</a>' if has_page(x) else E(disp(x, recs, lang)))
    if k == "frontera":
        by = {}
        for x in xs:
            by.setdefault(x["dpto"], []).append(x)
        out = ""
        for dep, ys in by.items():
            trs = "".join(f'<tr><td>{a(x)}</td><td>{E(x["city"])}</td><td>{t["tipo"].get(x["tipo"], x["tipo"])}</td>'
                          f'<td>{E(x.get("limitrofe") or "—")}</td><td>{t["status_closed"] if x.get("status") else t["status_open"]}</td></tr>' for x in ys)
            out += (f'<section class="card"><h2>{E(dep)}</h2><div class="table-wrap"><table class="sched"><thead><tr>'
                    f'<th scope="col">{th["name"]}</th><th scope="col">{t["f"]["city"]}</th><th scope="col">{th["tipo"]}</th><th scope="col">{th["lim"]}</th><th scope="col">{th["status"]}</th>'
                    f'</tr></thead><tbody>{trs}</tbody></table></div></section>')
        return out
    if k == "aeropuerto":
        out = ""
        for c in CLS_ORDER:
            ys = sorted([x for x in xs if x["cls"] == c], key=lambda x: x["name"])
            if not ys:
                continue
            trs = "".join(f'<tr><td>{a(x)}</td><td>{where(x, recs, lang)}</td>'
                          f'<td>{E(" / ".join(v for v in (x["tags"].get("iata"), x["tags"].get("icao")) if v) or "—")}</td></tr>' for x in ys)
            out += (f'<section class="card"><h2>{t["cls"][c]} <span class="muted">· {len(ys)}</span></h2><div class="table-wrap"><table class="sched"><thead><tr>'
                    f'<th scope="col">{th["name"]}</th><th scope="col">{th["where"]}</th><th scope="col">{th["codes"]}</th></tr></thead><tbody>{trs}</tbody></table></div></section>')
        return out
    if k == "tren":
        lis = "".join(f'<li><a href="{rel(ps, slug(f"tr:o:{x["dnm"]}", lang))}">{E(x["name"])}</a> <span class="muted">· {where(x, recs, lang)}</span></li>' for x in xs)
        pts = "".join(note(t["notes"]["tren"]) for _ in [0])
        return f'<section class="card"><h2>{t["kind_one"]["tren"]}</h2><ul class="near">{lis}</ul>{pts}<p class="muted">{t["f"]["src"]}: {src_html({"src": ["enc_transporte", "territorio_tren_2026", "pe_tren_2026", "osm"]}, P, lang)}</p></section>'
    by = {}
    for x in xs:
        by.setdefault(x["dist"][:2] if x.get("dist") else "", []).append(x)
    out = ""
    for dep in sorted(by, key=lambda d: dname(d, recs, lang)):
        ys = sorted(by[dep], key=lambda x: disp(x, recs, lang))
        extra = lambda x: (f' <span class="muted">· {t["intl_yes"] if x.get("intl") else t["intl_no"]}</span>' if k == "balsa" and x.get("intl") is not None else "")
        lis = "".join(f'<li>{a(x)} <span class="muted">· {E(dname(x["dist"], recs, lang))}</span>{extra(x)}</li>' for x in ys)
        out += f'<section class="card"><h2>{E(dname(dep, recs, lang) if dep != "00" else dname("0000", recs, lang))}</h2><ul class="near">{lis}</ul></section>'
    return out

# ---------------------------------------------------------------- карта
def write_geojson(items, recs):
    """site/search/transporte.geojson — слой «tr» карты и поиск. mz — с какого зума виден объект."""
    feats = []
    for x in items:
        if not x.get("loc"):
            continue
        k = x["kind"]
        if k == "aeropuerto":
            mz = {"intl": 4, "control": 6, "codigo": 7, "otros": 10}[x["cls"]]
        elif k == "frontera":
            mz = 7 if x.get("status") or x["tipo"] == "Aéreo" else 5
        else:
            mz = {"terminal": 8, "balsa": 8, "tren": 7}[k]
        if k == "frontera" and x["tipo"] == "Aéreo":
            continue   # на карте — сам аэропорт (у него ссылка на пост)
        p = {"id": x["id"], "kind": k, "name": disp(x, recs, "es"), "mz": mz,   # ru/es — адрес страницы от корня сайта
             "ru": "ru/" + pretty(target(x, "ru")), "es": "es/" + pretty(target(x, "es"))}
        if x.get("cls"): p["cls"] = x["cls"]
        if x.get("status"): p["closed"] = 1
        tg = x.get("tags", {})
        alt = " ".join(v for v in (tg.get("iata"), tg.get("icao")) if v)
        if x.get("dist"):
            alt += " " + dname(x["dist"], recs, "es") + " " + (recs.get(x["dist"], {}).get("name_ru") or "")
        if alt.strip(): p["alt"] = " ".join(alt.split())
        if k == "frontera" and x.get("limitrofe"): p["lim"] = x["limitrofe"]
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [x["lon"], x["lat"]]}, "properties": p})
    out = os.path.join(ROOT, "search", "transporte.geojson")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection", "meta": {"source": "© OpenStreetMap contributors; DNM", "license": "ODbL-1.0"}, "features": feats},
                  fh, ensure_ascii=False, separators=(",", ":"))
    return len(feats)

# ---------------------------------------------------------------- блок на страницах территорий
def district_block(r, recs, lang, ps):
    """Транспорт в дистрикте (или департаменте) — ссылки на страницы раздела."""
    D = load(); t = T[lang]
    code = r["code"]
    if r["level"] == "distrito":
        xs = [x for x in D["items"] if x.get("dist") == code]
    elif r["level"] == "departamento":
        xs = [x for x in D["items"] if x.get("dist", "")[:2] == code]
    else:
        return ""
    linked = {x["dnm"] for x in D["items"] if x["kind"] == "aeropuerto" and x.get("dnm")}
    xs = [x for x in xs if (has_page(x) or x["kind"] == "tren") and x["id"] not in linked]   # пост «Aéreo» — через сам аэропорт
    if not xs:
        return ""
    xs.sort(key=lambda x: (KIND_ORDER.index(x["kind"]), CLS_ORDER.index(x.get("cls", "intl")), x["name"]))
    lis = "".join(f'<li><a href="{rel(ps, target(x, lang))}">{E(disp(x, recs, lang))}</a> <span class="muted">· {E(kind_line(x, lang))}</span></li>' for x in xs[:15])
    return (f'<section class="card"><h2>{t["in_district_h"]}</h2><ul class="near">{lis}</ul>'
            f'<p><a href="{rel(ps, slug("transporte", lang))}">{t["in_district_more"]}</a></p></section>')

# ---------------------------------------------------------------- сборка
def build(recs, maps):
    import pages_inmigrantes
    D = load(); P = D; items = D["items"]
    proj = pages_inmigrantes.CountryProj(recs)
    from pages_inmigrantes import fdate, map_card_country
    n = 0
    dnm_date = D["sources"]["dnm_puestos"]["date"]
    for lang in LANGS:
        t = T[lang]
        hub = slug("transporte", lang)
        osm_note = t["osm_note"].format(d=fdate(D["sources"]["osm"]["date"], lang))
        # ---------- хаб
        cards = []
        for k in KIND_ORDER:
            h, p = t["kinds"][k]
            cnt = len([x for x in items if x["kind"] == k])
            cards.append(f'<a class="hub-card" href="{rel(hub, slug(f"tr:{k}", lang))}"><span class="ic">{icon(KINDS[k][2])}</span>'
                         f'<span><h3>{h}</h3><p>{p}</p><span class="status ready">{cnt} {plural(cnt, lang, t["items_w"])}</span></span></a>')
        main_pts = [x for x in items if x.get("loc") and (x["kind"] in ("frontera", "terminal") or x.get("cls") in ("intl", "control"))]
        body = (f'<div class="layout terr">{breadcrumbs([(t["country"], rel(hub, slug("home", lang))), (t["hub"], None)])}'
                f'<header class="terr-head"><h1 class="page-h1">{t["hub"]}</h1><p class="lead">{t["hub_lead"]}</p></header>'
                f'<div class="terr-grid"><div class="terr-main"><div class="hub-grid">{"".join(cards)}</div>'
                f'<p class="muted">{t["disclaimer"]} {osm_note}</p></div>'
                f'<aside class="terr-aside">{map_card_country(lang, hub, main_pts, proj, maps)}</aside></div></div>')
        page("transporte", lang, E(t["hub_title"]), E(t["hub_desc"]), body,
             schema_breadcrumb([(t["country"], f"/{lang}/"), (t["hub"], f"/{lang}/{hub[:-10]}")]), nav_active="transporte",
             head_extra='<script defer src="{up}../assets/js/terr-map.js"></script>\n')
        n += 1
        # ---------- виды
        for k in KIND_ORDER:
            ps = slug(f"tr:{k}", lang)
            h, p = t["kinds"][k]
            xs = [x for x in items if x["kind"] == k]
            lead = t["kind_lead"][k]
            if k == "frontera":
                lead = lead.format(n=len(xs), d=fdate(dnm_date, lang), k=len([x for x in xs if x.get("status")]))
            pts = [x for x in xs if x.get("loc") and x.get("cls") != "otros"]
            body = f'''<div class="layout terr">
  {breadcrumbs([(t["country"], rel(ps, slug("home", lang))), (t["hub"], rel(ps, hub)), (h, None)])}
  <header class="terr-head"><h1 class="page-h1">{h}</h1><p class="lead">{lead}</p></header>
  <div class="terr-grid"><div class="terr-main">{kind_main(k, items, P, recs, lang, ps)}<p class="muted">{t["disclaimer"]} {osm_note}</p></div>
  <aside class="terr-aside">{map_card_country(lang, ps, pts, proj, maps)}</aside></div>
</div>'''
            title = f'{h} — {t["country"]}'
            page(f"tr:{k}", lang, E(title), E(p), body,
                 schema_breadcrumb([(t["country"], f"/{lang}/"), (t["hub"], f"/{lang}/{hub[:-10]}"), (h, f"/{lang}/{ps[:-10]}")]),
                 nav_active="transporte", head_extra='<script defer src="{up}../assets/js/terr-map.js"></script>\n' if pts else "")
            n += 1
        # ---------- объекты
        for x in items:
            if not has_page(x):
                continue
            ps = slug(f"tr:o:{x['id']}", lang)
            k = x["kind"]; kh = t["kinds"][k][0]
            name = disp(x, recs, lang)
            main = item_body(x, P, recs, lang, ps, items) + near_block(x, items, recs, lang, ps) + links_block(x, recs, lang, ps)
            aside = map_card_country(lang, ps, [x], proj, maps) if x.get("loc") else ""
            body = f'''<div class="layout terr">
  {breadcrumbs([(t["country"], rel(ps, slug("home", lang))), (t["hub"], rel(ps, hub)), (kh, rel(ps, slug(f"tr:{k}", lang))), (E(name), None)])}
  <header class="terr-head"><p class="kicker">{E(kind_line(x, lang))}</p><h1 class="page-h1">{E(name)}</h1></header>
  <div class="terr-grid"><div class="terr-main">{main}<p class="muted">{t["disclaimer"]}</p></div><aside class="terr-aside">{aside}</aside></div>
</div>'''
            wh = where(x, recs, lang) if x.get("dist") else E(x.get("city", ""))
            if lang == "ru":
                title = f"{name} — {t['kind_one'][k].lower()}" + (f", {wh}" if wh else "") + ", Парагвай"
                desc = (f"{name}: " + ("часы работы и статус по DNM, " if k == "frontera" else "") + "где находится, точка на карте, что рядом. Источник и дата у каждой записи.")
            else:
                title = f"{name} — {t['kind_one'][k].lower()}" + (f", {wh}" if wh else "") + ", Paraguay"
                desc = (f"{name}: " + ("horario y estado según la DNM, " if k == "frontera" else "") + "ubicación, punto en el mapa y qué hay cerca. Fuente y fecha de cada dato.")
            ld = [schema_breadcrumb([(t["country"], f"/{lang}/"), (t["hub"], f"/{lang}/{hub[:-10]}"), (kh, f"/{lang}/{slug(f'tr:{k}', lang)[:-10]}"), (name, f"/{lang}/{ps[:-10]}")])]
            if x.get("loc"):
                ld.append({"@context": "https://schema.org", "@type": {"aeropuerto": "Airport", "terminal": "BusStation"}.get(k, "Place"),
                           "name": name, "url": f"{DOMAIN}/{lang}/{ps[:-10]}",
                           "geo": {"@type": "GeoCoordinates", "latitude": x["lat"], "longitude": x["lon"]},
                           **({"iataCode": x["tags"]["iata"]} if k == "aeropuerto" and x.get("tags", {}).get("iata") else {})})
            page(f"tr:o:{x['id']}", lang, E(title[:120]), E(desc), body, ld, nav_active="transporte", quiet=True,
                 head_extra='<script defer src="{up}../assets/js/terr-map.js"></script>\n' if x.get("loc") else "")
            n += 1
    g = write_geojson(items, recs)
    print(f"transporte: {n} страниц, на карте {g} точек")
