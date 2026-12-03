#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Этап 2: страницы территорий всей страны — департамент → дистрикт → барио/локалидад, RU + ES.

Данные — build-scripts/data/territorios.json.gz (готовит pipeline/prepare_site_territorios.py из INE).
Адреса: /<lang>/<departamento>/<distrito>/<barrio>/ ; Асунсьон (столица вне департаментов) —
/<lang>/asuncion/ и /<lang>/asuncion/<barrio>/. Указатель: /<lang>/territorios/ и /<lang>/territorios/<буква>/[<n>/].

Правила: только факты из данных (нет факта — нет блока); источник и дата у каждого блока; границы INE
приблизительные и без юридической силы — это сказано на каждой странице. Почтовых индексов нет (нет источника).
"""
import gzip, json, os, re, unicodedata, html
from collections import defaultdict
from build import (ROOT, DOMAIN, LANGS, page, register, slug, rel, breadcrumbs, schema_breadcrumb, icon, NAV_LABELS)

HERE = os.path.dirname(os.path.abspath(__file__))
PER_PAGE = 100
LETTERS = list("ABCDEFGHIJKLMNÑOPQRSTUVWXYZ") + ["0–9"]
LETTER_SLUG = lambda L: "enie" if L == "Ñ" else ("0-9" if L == "0–9" else L.lower())

E = html.escape

def fmt(n, lang, dec=0):
    if n is None:
        return None
    s = f"{n:,.{dec}f}"
    if lang == "ru":
        return s.replace(",", " ").replace(".", ",")
    return s.replace(",", "X").replace(".", ",").replace("X", ".")

def pct(a, b, lang):
    if not a or not b:
        return None
    return fmt(100 * a / b, lang, 1) + " %"

def display_name(n):
    n = re.sub(r"^Com Indig\b\.?", "Comunidad Indígena", n)
    n = re.sub(r"^Asent\.?\s", "Asentamiento ", n)
    return n

def first_letter(name):
    s = unicodedata.normalize("NFD", name.strip().upper())
    c = s[:1]
    if c == "N" and len(s) > 1 and s[1] == "̃":
        return "Ñ"
    if c.isdigit():
        return "0–9"
    return c if c in LETTERS else None

T = {
"ru": dict(
    country="Парагвай", index_title="Территории Парагвая", nav="territorii",
    lvl={"departamento": "Департамент", "distrito": "Дистрикт", "barrio": "Барио", "localidad": "Локалидад", "indigena": "Индейская община", "capital": "Столица"},
    lvl_note={"distrito": "муниципалитет", "barrio": "городской район", "localidad": "сельский населённый пункт", "indigena": "по данным переписи — община коренного народа"},
    population="Население", census_h="Население по переписи 2022", men="мужчины", women="женщины",
    age0="0–14 лет", age15="15–64 лет", age65="65 лет и старше", median="Медианный возраст", years="лет",
    dwellings="Частных жилищ (занятых)", el="с электричеством", inet="с интернетом",
    area="Площадь", km2="км²", density="Плотность", per_km2="чел./км²", code="Код INE",
    share_of="доля населения", of_district="дистрикта", of_department="департамента", of_country="страны",
    children_dep="Дистрикты", children_dis_urban="Городские барио", children_dis_rural="Локалидады и общины", children_cap="Барио Асунсьона",
    infra_h="Школы, медицина, полиция", in_area="в границах", schools="Учебных заведений", health="Публичных медучреждений", police="Подразделений полиции",
    near_h="Ближайшие", near_schools="Ближайшие учебные заведения", near_health="Ближайшие публичные медучреждения", near_police="Ближайшее подразделение полиции",
    km="км", public="публичное", private="частное",
    muni_h="Муниципалитет", muni_txt="Муниципальные здания по данным INE (2023)", on_osm="на карте OSM →", muni_none="Здание муниципалитета в слое INE для этого дистрикта не найдено.",
    law="Создан", streets_h="Улицы", streets_lead="Городские улицы с названием по слою «Vías» INE (2022), всего",
    streets_none="В слое INE нет городских улиц с названием для этого дистрикта.",
    map_h="На карте", map_alt="Контур территории на карте", map_btn="Интерактивная карта", map_full="Открыть на большой карте →",
    src_h="Источники", src_terr="Границы и названия", src_census="Перепись", src_poi="Школы, медицина, полиция, муниципалитеты", src_vias="Улицы",
    disclaimer="Границы INE приблизительные и не имеют юридической силы. Сайт не является официальным источником.",
    no_census="Итогов переписи для этой территории в данных INE нет.",
    postal_note="Почтовый индекс не показываем: открытого источника индексов по барио пока нет.",
    letters_h="Все территории по алфавиту", deps_h="Департаменты и столица", page_n="стр.", of="из",
    prev="← Пред.", next="След. →", items_on_letter="на «{L}»", total="территорий",
    districts_n="дистриктов", deps_n="департаментов и столица", barrios_n="барио и локалидадов",
),
"es": dict(
    country="Paraguay", index_title="Territorios del Paraguay", nav="territorii",
    lvl={"departamento": "Departamento", "distrito": "Distrito", "barrio": "Barrio", "localidad": "Localidad", "indigena": "Comunidad indígena", "capital": "Capital"},
    lvl_note={"distrito": "municipio", "barrio": "zona urbana", "localidad": "zona rural", "indigena": "según el censo, comunidad indígena"},
    population="Población", census_h="Población según el Censo 2022", men="hombres", women="mujeres",
    age0="0 a 14 años", age15="15 a 64 años", age65="65 años y más", median="Edad mediana", years="años",
    dwellings="Viviendas particulares ocupadas", el="con energía eléctrica", inet="con Internet",
    area="Superficie", km2="km²", density="Densidad", per_km2="hab./km²", code="Código INE",
    share_of="de la población", of_district="del distrito", of_department="del departamento", of_country="del país",
    children_dep="Distritos", children_dis_urban="Barrios urbanos", children_dis_rural="Localidades y comunidades", children_cap="Barrios de Asunción",
    infra_h="Escuelas, salud y policía", in_area="dentro de", schools="Locales educativos", health="Establecimientos de salud públicos", police="Dependencias policiales",
    near_h="Más cercanos", near_schools="Locales educativos más cercanos", near_health="Establecimientos de salud públicos más cercanos", near_police="Dependencia policial más cercana",
    km="km", public="público", private="privado",
    muni_h="Municipalidad", muni_txt="Edificios municipales según el INE (2023)", on_osm="ver en OSM →", muni_none="La capa del INE no registra la sede municipal de este distrito.",
    law="Creado por", streets_h="Calles", streets_lead="Calles urbanas con nombre según la capa «Vías» del INE (2022), en total",
    streets_none="La capa del INE no registra calles urbanas con nombre en este distrito.",
    map_h="En el mapa", map_alt="Contorno del territorio en el mapa", map_btn="Mapa interactivo", map_full="Abrir en el mapa grande →",
    src_h="Fuentes", src_terr="Límites y nombres", src_census="Censo", src_poi="Escuelas, salud, policía, municipalidades", src_vias="Calles",
    disclaimer="Los límites del INE son aproximados y no tienen alcance legal. Este sitio no es una fuente oficial.",
    no_census="Los datos del INE no incluyen resultados censales para este territorio.",
    postal_note="No mostramos código postal: aún no hay una fuente abierta de códigos por barrio.",
    letters_h="Todos los territorios por orden alfabético", deps_h="Departamentos y capital", page_n="pág.", of="de",
    prev="← Ant.", next="Sig. →", items_on_letter="con «{L}»", total="territorios",
    districts_n="distritos", deps_n="departamentos y la capital", barrios_n="barrios y localidades",
),
}

def kind(r):
    if r["level"] != "barrio_localidad":
        return r["level"]
    if r["name"].lower().startswith("comunidad indígena"):
        return "indigena"
    return "barrio" if r.get("urban") else "localidad"

def lead_text(r, recs, lang):
    """Уникальный абзац из фактов записи (без шаблонной воды)."""
    t = T[lang]; c = r.get("census") or {}
    name = display_name(r["name"]); pop = c.get("pob1")
    if lang == "ru" and r.get("name_ru") and r["level"] == "distrito":
        name = f'{r["name_ru"]} ({name})'
    parts = []
    if r["level"] == "departamento":
        nd = len(r.get("children", []))
        nb = sum(len(recs[d].get("children", [])) for d in r.get("children", []))
        if lang == "ru":
            parts.append(f"{name} — департамент Парагвая: {nd} {t['districts_n']}, {fmt(nb, lang)} {t['barrios_n']} по классификации INE.")
            if pop: parts.append(f"По переписи 2022 года здесь жили {fmt(pop, lang)} человек.")
        else:
            parts.append(f"{name} es un departamento del Paraguay con {nd} {t['districts_n']} y {fmt(nb, lang)} {t['barrios_n']} según la clasificación del INE.")
            if pop: parts.append(f"Según el Censo 2022, tenía {fmt(pop, lang)} habitantes.")
    elif r["level"] == "distrito":
        dep = recs.get(r["dpto"]); capital = r["dpto"] == "00"
        nb = len(r.get("children", []))
        nu = sum(1 for k in r.get("children", []) if recs[k].get("urban"))
        if lang == "ru":
            where = "столица Парагвая" if capital else f"дистрикт (муниципалитет) департамента {display_name(dep['name'])}"
            parts.append(f"{name} — {where}; по классификации INE в нём {nb} барио и локалидадов, из них {nu} городских.")
            if pop: parts.append(f"По переписи 2022 года население — {fmt(pop, lang)} человек.")
            if r.get("law"): parts.append(f"Дистрикт создан: {E(r['law'])}.")
        else:
            where = "la capital del Paraguay" if capital else f"un distrito (municipio) del departamento de {display_name(dep['name'])}"
            parts.append(f"{name} es {where}; según el INE comprende {nb} barrios y localidades, {nu} de ellos urbanos.")
            if pop: parts.append(f"Según el Censo 2022, su población era de {fmt(pop, lang)} habitantes.")
            if r.get("law"): parts.append(f"Distrito creado por {E(r['law'])}.")
    else:
        dis = recs[r["parent"]]; dep = recs.get(r["dpto"]); k = kind(r)
        dpop = (dis.get("census") or {}).get("pob1")
        cnt = r.get("counts", {})
        near_s = (r.get("near") or {}).get("educacion") or []
        if lang == "ru":
            kind_ru = {"barrio": "городской барио", "localidad": "сельская локалидад", "indigena": "индейская община"}[k]
            where = "Асунсьона" if r["dpto"] == "00" else f"дистрикта {display_name(dis['name'])} (департамент {display_name(dep['name'])})"
            parts.append(f"{name} — {kind_ru} {where}.")
            if pop:
                s = f"По переписи 2022 года здесь жили {fmt(pop, lang)} человек"
                if dpop: s += f" — {pct(pop, dpop, lang)} населения " + ("столицы" if r['dpto'] == '00' else "дистрикта")
                parts.append(s + ".")
            if cnt.get("educacion") or cnt.get("salud_publica"):
                parts.append(f"В границах по данным INE: учебных заведений — {cnt.get('educacion', 0)}, публичных медучреждений — {cnt.get('salud_publica', 0)}.")
            elif near_s:
                parts.append(f"Ближайшее учебное заведение по данным INE — «{E(near_s[0]['name'] or '—')}», {fmt(near_s[0]['km'], lang, 1)} км.")
        else:
            kind_es = {"barrio": "un barrio urbano", "localidad": "una localidad rural", "indigena": "una comunidad indígena"}[k]
            where = "de Asunción" if r["dpto"] == "00" else f"del distrito de {display_name(dis['name'])} (departamento de {display_name(dep['name'])})"
            parts.append(f"{name} es {kind_es} {where}.")
            if pop:
                s = f"Según el Censo 2022 tenía {fmt(pop, lang)} habitantes"
                if dpop: s += f", el {pct(pop, dpop, lang)} de la población " + ("de la capital" if r['dpto'] == '00' else "del distrito")
                parts.append(s + ".")
            if cnt.get("educacion") or cnt.get("salud_publica"):
                parts.append(f"Dentro de sus límites, según el INE, hay {cnt.get('educacion', 0)} locales educativos y {cnt.get('salud_publica', 0)} establecimientos de salud públicos.")
            elif near_s:
                parts.append(f"El local educativo más cercano según el INE es «{E(near_s[0]['name'] or '—')}», a {fmt(near_s[0]['km'], lang, 1)} km.")
    return " ".join(parts)

def minimap_svg(r, maps, page_slug, lang):
    m = r["map"]; key = m["key"]; mp = maps[key]
    own = m.get("self") or mp["kids"].get(r["code"], "")
    up = "../" * page_slug.count("/") + "../"
    return (f'<svg class="minimap" viewBox="0 0 {mp["w"]} {mp["h"]}" role="img" aria-label="{T[lang]["map_alt"]}">'
            f'<image href="{up}assets/maps/{key}.svg" x="0" y="0" width="{mp["w"]}" height="{mp["h"]}"/>'
            f'<path d="{own}" class="mm-self"/></svg>')

def write_map_files(maps):
    out = os.path.join(ROOT, "assets", "maps"); os.makedirs(out, exist_ok=True)
    for key, mp in maps.items():
        kids = "".join(f'<path d="{d}"/>' for d in mp["kids"].values() if d)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {mp["w"]} {mp["h"]}">'
               f'<path d="{mp["ctx"]}" fill="#EFEFFB" stroke="#3B3FA6" stroke-width="1.2" stroke-linejoin="round"/>'
               f'<g fill="none" stroke="#B9BCE6" stroke-width="0.6" stroke-linejoin="round">{kids}</g></svg>')
        with open(os.path.join(out, f"{key}.svg"), "w", encoding="utf-8") as f:
            f.write(svg)
    print(f"maps: {len(maps)} svg")

def census_block(r, recs, lang):
    t = T[lang]; c = r.get("census")
    if not c or not c.get("pob1"):
        return f'<section class="card"><h2>{t["census_h"]}</h2><p class="muted">{t["no_census"]}</p></section>'
    rows = [(t["population"], fmt(c["pob1"], lang))]
    if c.get("pob2") is not None and c.get("pob3") is not None:
        rows.append((f'{t["men"]} / {t["women"]}', f'{fmt(c["pob2"], lang)} / {fmt(c["pob3"], lang)}'))
    for k, lab in (("pob4", t["age0"]), ("pob5", t["age15"]), ("pob6", t["age65"])):
        if c.get(k) is not None:
            rows.append((lab, f'{fmt(c[k], lang)} <span class="muted">({pct(c[k], c["pob1"], lang)})</span>'))
    if c.get("pob7"):
        rows.append((t["median"], f'{fmt(c["pob7"], lang, 0)} {t["years"]}'))
    if c.get("viv2"):
        rows.append((t["dwellings"], fmt(c["viv2"], lang)))
        if c.get("viv4") is not None: rows.append((f'… {t["el"]}', pct(c["viv4"], c["viv2"], lang) or "—"))
        if c.get("viv48") is not None: rows.append((f'… {t["inet"]}', pct(c["viv48"], c["viv2"], lang) or "—"))
    trs = "".join(f"<tr><th scope='row'>{a}</th><td>{b}</td></tr>" for a, b in rows)
    return f'<section class="card" id="poblacion"><h2>{t["census_h"]}</h2><div class="table-wrap"><table class="kv">{trs}</table></div></section>'

def facts_block(r, recs, lang, parent_pop):
    t = T[lang]; c = r.get("census") or {}
    rows = []
    if c.get("pob1"):
        rows.append((t["population"], fmt(c["pob1"], lang)))
    if r.get("area_km2"):
        rows.append((t["area"], f'{fmt(r["area_km2"], lang, 1 if r["area_km2"] < 100 else 0)} {t["km2"]}'))
        if c.get("pob1") and r["area_km2"] > 0:
            d = c["pob1"] / r["area_km2"]
            rows.append((t["density"], f'{fmt(d, lang, 1 if d < 10 else 0)} {t["per_km2"]}'))
    if c.get("pob1") and parent_pop:
        rows.append((t["share_of"], pct(c["pob1"], parent_pop, lang)))
    rows.append((t["code"], f'<code>{r["code"]}</code>'))
    return "<dl class='facts'>" + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in rows) + "</dl>"

def children_block(r, recs, lang, page_slug, cslug):
    t = T[lang]; kids = r.get("children", [])
    if not kids:
        return ""
    def li(k):
        x = recs[k]; p = (x.get("census") or {}).get("pob1")
        return (f'<li><a href="{rel(page_slug, cslug(k))}">{E(display_name(x["name"]))}</a>'
                + (f' <span class="muted">{fmt(p, lang)}</span>' if p else "") + "</li>")
    if r["level"] == "departamento":
        return f'<section class="card" id="hijos"><h2>{t["children_dep"]} <span class="count">{len(kids)}</span></h2><ul class="cols">{"".join(li(k) for k in kids)}</ul></section>'
    urb = [k for k in kids if recs[k].get("urban")]; rur = [k for k in kids if not recs[k].get("urban")]
    out = ""
    h_urb = t["children_cap"] if r["dpto"] == "00" else t["children_dis_urban"]
    if urb:
        out += f'<section class="card" id="barrios"><h2>{h_urb} <span class="count">{len(urb)}</span></h2><ul class="cols">{"".join(li(k) for k in urb)}</ul></section>'
    if rur:
        out += f'<section class="card" id="localidades"><h2>{t["children_dis_rural"]} <span class="count">{len(rur)}</span></h2><ul class="cols">{"".join(li(k) for k in rur)}</ul></section>'
    return out

def infra_block(r, lang):
    t = T[lang]; cnt = r.get("counts") or {}
    rows = [(t["schools"], cnt.get("educacion", 0)), (t["health"], cnt.get("salud_publica", 0)), (t["police"], cnt.get("policia", 0))]
    stat = "".join(f'<div class="stat"><b>{fmt(v, lang)}</b><span>{a}</span></div>' for a, v in rows)
    near = ""
    if r.get("near"):
        def lst(items, h):
            if not items:
                return ""
            lis = "".join(f'<li><span>{E(i["name"] or "—")}</span> <span class="muted">{E(i["type"] or "")}'
                          f'{(" · " + (t["private"] if "priv" in i["sector"].lower() else t["public"])) if i.get("sector") else ""}'
                          f' · {fmt(i["km"], lang, 1)} {t["km"]}</span></li>' for i in items)
            return f'<h3>{h}</h3><ul class="near">{lis}</ul>'
        n = r["near"]
        near = lst(n.get("educacion"), t["near_schools"]) + lst(n.get("salud_publica"), t["near_health"]) + lst(n.get("policia"), t["near_police"])
    return f'<section class="card" id="infra"><h2>{t["infra_h"]}</h2><div class="stats">{stat}</div>{near}</section>'

def muni_block(r, lang):
    t = T[lang]; ms = r.get("municipalidad") or []
    if not ms:
        return f'<section class="card" id="municipalidad"><h2>{t["muni_h"]}</h2><p class="muted">{t["muni_none"]}</p></section>'
    osm = lambda m: f'https://www.openstreetmap.org/?mlat={m["lat"]}&amp;mlon={m["lon"]}#map=18/{m["lat"]}/{m["lon"]}'
    lis = "".join(f'<li><span>{E(m["type"])}</span>' + (f' <span class="muted">· {E(m["name"])}</span>' if m.get("name") and m["name"].lower() not in m["type"].lower() else "")
                  + f' <a class="muted" href="{osm(m)}" rel="nofollow">{t["on_osm"]}</a></li>' for m in ms)
    return f'<section class="card" id="municipalidad"><h2>{t["muni_h"]}</h2><p class="muted">{t["muni_txt"]}:</p><ul class="near">{lis}</ul></section>'

def streets_block(r, lang, ps=None):
    t = T[lang]; st = r.get("streets") or []
    import pages_ciudad
    city, linked = pages_ciudad.district_streets(r["code"], None)
    if linked:   # у города свои страницы улиц (этап 4) — ссылки вместо простого списка INE
        groups = defaultdict(list)
        for n, pid in linked:
            groups[first_letter(n) or "#"].append((n, pid))
        det = "".join(f'<details><summary>{L} <span class="muted">{len(v)}</span></summary><ul class="cols">'
                      + "".join(f'<li><a href="{rel(ps, slug(pid, lang))}">{E(n)}</a></li>' for n, pid in v) + "</ul></details>"
                      for L, v in sorted(groups.items(), key=lambda kv: (kv[0] == "#", LETTERS.index(kv[0]) if kv[0] in LETTERS else 99)))
        links = (f'<p><a href="{rel(ps, slug(f"c:{city}:calles", lang))}">{pages_ciudad.T[lang]["city_streets_link"].format(city=("Энкарнасьона" if city == "encarnacion" else r.get("name_ru") or r["name"]) if lang == "ru" else r["name"])}</a> · '
                 f'<a href="{rel(ps, slug(f"c:{city}:lugares", lang))}">{pages_ciudad.T[lang]["city_places_link"]}</a></p>')
        return f'<section class="card" id="calles"><h2>{t["streets_h"]} <span class="count">{fmt(len(linked), lang)}</span></h2>{links}{det}</section>' 
    if not st:
        return f'<section class="card" id="calles"><h2>{t["streets_h"]}</h2><p class="muted">{t["streets_none"]}</p></section>'
    groups = defaultdict(list)
    for n, _ in st:
        groups[first_letter(n) or "#"].append(n)
    det = "".join(f'<details><summary>{L} <span class="muted">{len(v)}</span></summary><ul class="cols">{"".join(f"<li>{E(x)}</li>" for x in v)}</ul></details>'
                  for L, v in sorted(groups.items(), key=lambda kv: (kv[0] == "#", LETTERS.index(kv[0]) if kv[0] in LETTERS else 99)))
    return f'<section class="card" id="calles"><h2>{t["streets_h"]} <span class="count">{fmt(len(st), lang)}</span></h2><p class="muted">{t["streets_lead"]} {fmt(len(st), lang)}.</p>{det}</section>'

def sources_block(r, meta, lang):
    t = T[lang]; s = meta["sources"]
    items = [(t["src_terr"], s["territorios"]), (t["src_census"], s["censo"])]
    if r["level"] != "departamento":
        items.append((t["src_poi"], s["poi"]))
    if r["level"] == "distrito":
        items.append((t["src_vias"], s["vias"]))
    lis = "".join(f'<li><b>{a}:</b> {E(b["name"])} — {b["date"]}</li>' for a, b in items)
    extra = f'<li>{t["postal_note"]}</li>' if r["level"] == "barrio_localidad" else ""
    return (f'<section class="card sources" id="fuentes"><h2>{t["src_h"]}</h2><ul>{lis}{extra}</ul>'
            f'<p class="muted">{t["disclaimer"]}</p></section>')

def build():
    with gzip.open(os.path.join(HERE, "data", "territorios.json.gz"), "rt", encoding="utf-8") as f:
        data = json.load(f)
    recs, maps, meta = data["territorios"], data["maps"], data["meta"]
    write_map_files(maps)

    def tslug(code):
        return "/".join(recs[code]["path"]) + "/index.html"
    skip = {"00"}   # департамент «Асунсьон»: страница — у дистрикта-столицы
    for code in recs:
        if code not in skip:
            register(f"t:{code}", {l: tslug(code) for l in LANGS})
    register("territorii", {l: "territorios/index.html" for l in LANGS})
    import pages_ciudad, pages_inmigrantes, pages_transporte
    pages_ciudad.register_all(recs)
    pages_inmigrantes.register_all()
    pages_transporte.register_all()

    n = 0
    for lang in LANGS:
        t = T[lang]
        idx = slug("territorii", lang)
        karta = slug("karta", lang)
        for code, r in recs.items():
            if code in skip:
                continue
            ps = tslug(code)
            # хлебные крошки
            chain = []; x = r
            while x is not None:
                chain.append(x); x = recs.get(x["parent"]) if x.get("parent") else None
            chain = [c for c in reversed(chain) if c["code"] not in skip]
            crumbs = [(t["country"], rel(ps, idx))] + [(display_name(c["name"]), rel(ps, tslug(c["code"]))) for c in chain[:-1]] + [(display_name(r["name"]), None)]
            k = kind(r) if r["level"] == "barrio_localidad" else ("capital" if r["dpto"] == "00" and r["level"] == "distrito" else r["level"])
            label = t["lvl"][k] + (f' · {t["lvl_note"][k]}' if k in t["lvl_note"] else "")
            parent = recs.get(r["parent"]) if r.get("parent") else None
            parent_pop = (parent.get("census") or {}).get("pob1") if parent else None
            name = display_name(r["name"])
            sub_ru = f'<p class="alt-name">{E(r["name_ru"])}</p>' if lang == "ru" and r.get("name_ru") else ""
            main = census_block(r, recs, lang)
            if r["level"] == "distrito":
                main += muni_block(r, lang)
            main += infra_block(r, lang)
            main += pages_transporte.district_block(r, recs, lang, ps)
            main += children_block(r, recs, lang, ps, tslug)
            if r["level"] == "distrito":
                main += streets_block(r, lang, ps)
            if r["level"] == "barrio_localidad":
                main += pages_ciudad.barrio_block(code, lang, ps)
            main += sources_block(r, meta, lang)
            up_root = "../" * ps.count("/") + "../"
            aside = (f'<div class="card mapcard" data-terr-map data-root="{up_root}" data-code="{r["code"]}" data-bbox="{json.dumps(r["bbox"])}">'
                     f'<h2>{t["map_h"]}</h2><div class="tm-holder">{minimap_svg(r, maps, ps, lang)}</div>'
                     f'<div class="tm-actions"><button type="button" class="tm-open">{t["map_btn"]}</button>'
                     f'<a href="{rel(ps, karta)}?t={r["code"]}">{t["map_full"]}</a></div>'
                     f'{facts_block(r, recs, lang, parent_pop)}</div>')
            body = f'''<div class="layout terr">
  {breadcrumbs(crumbs)}
  <header class="terr-head"><p class="kicker">{label}</p><h1 class="page-h1">{E(name)}</h1>{sub_ru}
  <p class="lead">{lead_text(r, recs, lang)}</p></header>
  <div class="terr-grid"><div class="terr-main">{main}</div><aside class="terr-aside">{aside}</aside></div>
</div>'''
            pop = (r.get("census") or {}).get("pob1")
            dep_name = display_name(recs[r["dpto"]]["name"]) if r["dpto"] in recs else ""
            if lang == "ru":
                rn = f"{r['name_ru']} ({name})" if r.get("name_ru") and r["level"] == "distrito" else name
                title = f"{rn} — {t['lvl'][k].lower()}" + (f", {dep_name}" if r["level"] != "departamento" and r["dpto"] != "00" else "") + ", Парагвай"
                desc = f"{name}: население по переписи 2022" + (f" — {fmt(pop, lang)} чел." if pop else "") + ", граница на карте, школы и медицина по данным INE."
            else:
                title = f"{name} — {t['lvl'][k]}" + (f", {dep_name}" if r["level"] != "departamento" and r["dpto"] != "00" else "") + ", Paraguay"
                desc = f"{name}: población según el Censo 2022" + (f" ({fmt(pop, lang)} hab.)" if pop else "") + ", límites en el mapa, escuelas y salud según el INE."
            place = {"@context": "https://schema.org", "@type": "AdministrativeArea" if r["level"] != "barrio_localidad" else "Place",
                     "name": name, "url": f"{DOMAIN}/{lang}/{ps[:-len('index.html')]}",
                     "geo": {"@type": "GeoCoordinates", "latitude": r["lat"], "longitude": r["lon"]},
                     "address": {"@type": "PostalAddress", "addressCountry": "PY", **({"addressRegion": dep_name} if dep_name and r["dpto"] != "00" else {})}}
            if parent and parent["code"] not in skip:
                place["containedInPlace"] = {"@type": "AdministrativeArea", "name": display_name(parent["name"])}
            bc = schema_breadcrumb([(t["country"], f"/{lang}/territorios/")] + [(display_name(c["name"]), f"/{lang}/{tslug(c['code'])[:-len('index.html')]}") for c in chain])
            page(f"t:{code}", lang, E(title), E(desc), body, [place, bc], nav_active="territorii", quiet=True,
                 head_extra='<script defer src="{up}../assets/js/terr-map.js"></script>\n')
            n += 1
        build_index(recs, lang, tslug, skip)
    pages_ciudad.build(recs, maps)
    pages_inmigrantes.build(recs, maps)
    pages_transporte.build(recs, maps)
    print(f"territorios: {n} страниц")

def build_index(recs, lang, tslug, skip):
    t = T[lang]
    idx = slug("territorii", lang)
    deps = sorted([r for r in recs.values() if r["level"] == "departamento" and r["code"] not in skip], key=lambda r: r["name"])
    capital = next(r for r in recs.values() if r["level"] == "distrito" and r["dpto"] == "00")
    rows = [capital] + deps
    lis = "".join(f'<li><a class="hub-card" href="{rel(idx, tslug(r["code"]))}"><span class="ic">{icon("territorii")}</span><span><h3>{E(display_name(r["name"]))}</h3>'
                  f'<p>{(E(r["name_ru"]) + " · ") if lang == "ru" and r.get("name_ru") else ""}{fmt((r.get("census") or {}).get("pob1"), lang) or "—"} · '
                  f'{len(r.get("children", []))} {t["districts_n"] if r["level"] == "departamento" else t["barrios_n"]}</p></span></a></li>' for r in rows)
    # все территории (дистрикты + барио) по буквам
    by_letter = defaultdict(list)
    for code, r in recs.items():
        if r["level"] in ("distrito", "barrio_localidad") and code not in skip:
            L = first_letter(display_name(r["name"]))
            if L: by_letter[L].append(r)
    for L in by_letter:
        by_letter[L].sort(key=lambda r: (display_name(r["name"]), r["code"]))
    total = sum(len(v) for v in by_letter.values())
    def letter_nav(cur_slug, active=None):
        return '<nav class="letters" aria-label="A–Z">' + "".join(
            (f'<a href="{rel(cur_slug, f"territorios/{LETTER_SLUG(L)}/index.html")}"' + (' aria-current="page"' if L == active else "") + f'>{L}</a>') if by_letter.get(L) else f'<span>{L}</span>'
            for L in LETTERS) + "</nav>"
    body = f'''<div class="layout">
  <h1 class="page-h1">{t["index_title"]}</h1>
  <p class="lead">{fmt(len(deps), lang)} {t["deps_n"]} · {fmt(sum(1 for r in recs.values() if r["level"] == "distrito"), lang)} {t["districts_n"]} · {fmt(sum(1 for r in recs.values() if r["level"] == "barrio_localidad"), lang)} {t["barrios_n"]}</p>
  <h2 class="section-label">{t["deps_h"]}</h2>
  <ul class="hub-grid plain">{lis}</ul>
  <h2 class="section-label">{t["letters_h"]} · {fmt(total, lang)}</h2>
  {letter_nav(idx)}
</div>'''
    title = t["index_title"] + (" — департаменты, дистрикты, барио" if lang == "ru" else " — departamentos, distritos, barrios")
    desc = ("Все департаменты, дистрикты, барио и локалидады Парагвая по данным INE: население по переписи 2022, границы, школы и медицина."
            if lang == "ru" else "Todos los departamentos, distritos, barrios y localidades del Paraguay según el INE: población del Censo 2022, límites, escuelas y salud.")
    page("territorii", lang, title, desc, body, schema_breadcrumb([(t["country"], f"/{lang}/territorios/")]), nav_active="territorii")
    # страницы букв с пагинацией
    for L, items in by_letter.items():
        pages = [items[i:i + PER_PAGE] for i in range(0, len(items), PER_PAGE)]
        for pi, chunk in enumerate(pages, 1):
            pid = f"tl:{L}:{pi}"
            ls = f"territorios/{LETTER_SLUG(L)}/" + (f"{pi}/" if pi > 1 else "") + "index.html"
            register(pid, {l: ls for l in LANGS})
            def lvl(r):
                k = kind(r) if r["level"] == "barrio_localidad" else ("capital" if r["dpto"] == "00" else "distrito")
                return t["lvl"][k]
            def where(r):
                if r["level"] == "distrito":
                    return display_name(recs[r["dpto"]]["name"]) if r["dpto"] != "00" else ""
                d = recs[r["parent"]]
                return display_name(d["name"]) + ("" if r["dpto"] == "00" else ", " + display_name(recs[r["dpto"]]["name"]))
            rows_html = "".join(f'<li><a href="{rel(ls, tslug(r["code"]))}">{E(display_name(r["name"]))}</a>'
                                f' <span class="muted">{lvl(r)}{" · " + E(where(r)) if where(r) else ""}</span></li>' for r in chunk)
            pager = ""
            if len(pages) > 1:
                link = lambda i: rel(ls, f"territorios/{LETTER_SLUG(L)}/" + (f"{i}/" if i > 1 else "") + "index.html")
                pager = '<nav class="pager">' + (f'<a href="{link(pi - 1)}">{t["prev"]}</a>' if pi > 1 else "") + "".join(
                    f'<a href="{link(i)}"' + (' aria-current="page"' if i == pi else "") + f">{i}</a>" for i in range(1, len(pages) + 1)) + (
                    f'<a href="{link(pi + 1)}">{t["next"]}</a>' if pi < len(pages) else "") + "</nav>"
            body = f'''<div class="layout">
  {breadcrumbs([(t["country"], rel(ls, idx)), (L, None)])}
  <h1 class="page-h1">{t["index_title"]}: {L}</h1>
  {letter_nav(ls, L)}
  <p class="muted">{t["items_on_letter"].format(L=L)} · {fmt(len(items), lang)} {t["total"]} · {t["page_n"]} {pi} {t["of"]} {len(pages)}</p>
  <ul class="list-rows">{rows_html}</ul>
  {pager}
</div>'''
            ttl = f"{t['index_title']}: {L}" + (f" ({t['page_n']} {pi})" if pi > 1 else "")
            page(pid, lang, ttl, ttl + " — INE, Censo 2022.", body, nav_active="territorii", quiet=True)

if __name__ == "__main__":
    build()
