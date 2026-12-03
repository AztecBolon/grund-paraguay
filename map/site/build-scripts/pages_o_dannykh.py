#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""«О данных» (каркас этапа 0).

Содержание — из issledovanie-karta-paragvaya.md (§2 зоны, §3 каталог источников,
§6 правовые условия). Даты выгрузки появятся на этапе 1: до первой загрузки в
колонке даты нейтральная формулировка, без выдуманных дат (правило 2).
Атрибуция по Декрету 4064/2015, ст. 38: источник, по возможности дата обновления,
без впечатления официальности; OSM — «© OpenStreetMap contributors» (ODbL)."""
from build import page, icon, href_to, breadcrumbs, schema_breadcrumb, SITE_NAME
import json as _json, os as _os
# Открытые данные, производные от OSM (ODbL) — tools/export_opendata.py; если архива нет, ссылки не ставим
_OD = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "data", "datos-abiertos.json")
OD = _json.load(open(_OD, encoding="utf-8")) if _os.path.exists(_OD) else None
def _od(lang):
    if not OD:
        return ("Производные данные OSM будут опубликованы отдельно на тех же условиях." if lang == "ru"
                else "Los datos derivados de OSM se publicarán por separado en las mismas condiciones.")
    c = OD["counts"]; mb = f'{OD["bytes"] / 1e6:.1f}'.replace(".", ",")
    href = f'../datos-abiertos/{OD["file"]}'
    if lang == "ru":
        return (f'Производные данные OSM опубликованы на тех же условиях (ODbL 1.0): <a href="{href}">архив GeoJSON</a> ({mb} МБ, собран '
                f'{".".join(reversed(OD["date"].split("-")))}) — {c["calles"]} улиц, {c["lugares"]} объектов с идентификаторами всех источников, '
                f'{c["lineas"]} автобусных линий, {c["numeros_casa"]} номеров домов и скрипты, которыми собраны данные и тайлы карты.')
    return (f'Los datos derivados de OSM se publican en las mismas condiciones (ODbL 1.0): <a href="{href}">archivo GeoJSON</a> ({mb} MB, generado el '
            f'{"/".join(reversed(OD["date"].split("-")))}): {c["calles"]} calles, {c["lugares"]} lugares con los identificadores de todas las fuentes, '
            f'{c["lineas"]} líneas de ómnibus, {c["numeros_casa"]} números de casa y los scripts con los que se generaron los datos y las teselas.')

OSM_COPYRIGHT = "https://www.openstreetmap.org/copyright"

T = {
"ru": dict(
    title=f"О данных: источники, лицензии и полнота — {SITE_NAME}",
    description="Откуда берутся данные справочника Парагвая: OpenStreetMap, INE, Overture, Google Open Buildings, реестры MEC и MSPBS. Лицензии, атрибуция и чего ждать в каждой зоне.",
    home="Главная", h1="О данных",
    lead="Справочник собран из открытых данных. Здесь — откуда они берутся, на каких условиях используются и насколько полны в разных частях страны.",
    status="Опубликованы территории по данным INE. Объекты, улицы и карта появятся на следующих этапах.",
    h_short="Коротко",
    short=[
        "Сайт не является официальным источником и не связан с государственными органами Парагвая.",
        "У каждой записи хранятся источник, лицензия, дата выгрузки и зона качества (см. ниже).",
        "Если факта нет в источниках, поле остаётся пустым — мы его не дорисовываем.",
        "Данные OpenStreetMap хранятся отдельным слоем от остальных источников.",
    ],
    h_sources="Источники",
    cols=("Источник", "Что берём", "Лицензия", "Дата выгрузки"),
    pending="ещё не загружался",
    sources=[
        ("OpenStreetMap (выгрузка Geofabrik)", "Подложка карты, дороги и улицы, объекты, остановки", "ODbL 1.0", "05.10.2026 (данные на 03.10.2026)"),
        ("Instituto Nacional de Estadística (INE), геопортал", "Границы и справочник территорий: департаменты, дистрикты, барио, локалидады", "Декрет 4064/2015", "05.10.2026 (слои: 23.03.2026 – 15.09.2026)"),
        ("INE — Censo Nacional de Población y Viviendas 2022", "Население, возраст, жилища по дистриктам и барио", "Декрет 4064/2015", "05.10.2026 (публикация 17.12.2025, 13.08.2026)"),
        ("INE — слои объектов", "Учебные заведения, публичные медучреждения, полиция, муниципальные здания", "Декрет 4064/2015", "05.10.2026 (слои: 14.12.2023 – 05.02.2026)"),
        ("INE — «Vías Paraguay 2022»", "Названия городских улиц", "Декрет 4064/2015", "05.10.2026 (слой: 06.11.2023)"),
        ("Overture Maps — Places", "Объекты (организации), с фильтром по уровню уверенности", "CDLA-Permissive 2.0", "05.10.2026 (релиз 2026-09-23.1)"),
        ("Google Open Buildings v3 (слой INE «OPEN_BUILDINGS_PY_1»)", "Контуры зданий в Энкарнасьоне и Большом Асунсьоне, где их нет в OSM: 522 797 контуров с уверенностью модели ≥ 0,70, не пересекающихся со зданиями OSM", "CC BY 4.0 (Google); public_domain в метаданных INE", "13.10.2026 (слой INE: 05.01.2024 / 12.03.2026)"),
        ("Valhalla (ПО с открытым кодом) на данных OpenStreetMap", "Маршруты на машине и пешком на карте", "MIT (ПО), ODbL 1.0 (данные)", "граф маршрутов собран 05.10.2026 из выгрузки OSM"),
        ("Сайты госучреждений, муниципалитетов, посольств и банков (DNM, МИД Парагвая, муниципалитеты Энкарнасьона и Асунсьона, МИД России, Auswärtiges Amt и др.)", "Раздел «Иммигрантам»: адреса, часы, телефоны, расписание автовокзала Энкарнасьона — у каждой записи своя ссылка и дата", "Декрет 4064/2015 (госданные Парагвая); прочие — факты со ссылкой на источник", "12.10.2026 (даты страниц — у каждой записи)"),
        ("Раздел «Транспорт»: DNM — «Puestos de Control Migratorio» и OpenStreetMap", "Все 45 пунктов пограничного контроля (часы, адреса, статус — как на сайте DNM); аэропорты и аэродромы, автовокзалы, паромные переправы и ЖД-станция — по OSM", "Декрет 4064/2015 (DNM); ODbL 1.0 (OSM)", "21.10.2026 (страница DNM обновлена 16.10.2026; данные OSM на 20.10.2026)"),
    ],
    h_not="Что мы не используем",
    not_used=[
        "Google Maps и Street View — только для ручной визуальной проверки; данные оттуда не извлекаются.",
        "Кадастр SNC — без массовой выгрузки поштучных запросов.",
    ],
    h_attr="Атрибуция",
    attr=[
        f'Данные карты © <a href="{OSM_COPYRIGHT}">участники OpenStreetMap</a> (OpenStreetMap contributors), лицензия ODbL. Тайлы карты собраны из OSM, INE и Overture; слои каждого источника в тайлах раздельные. ' + _od("ru"),
        'Государственные данные Парагвая используются по Декрету 4064/2015 (ст. 38) и <a href="https://www.ine.gov.py/microdatos/license.php">лицензии INE на публичную информацию</a>: с указанием источника и даты последнего обновления. Использование не означает поддержки сайта государством. Границы INE приблизительные и не имеют юридической силы.',
        "Overture Maps — по лицензии CDLA-Permissive 2.0; Google Open Buildings — по лицензии CC BY 4.0.",
    ],
    h_zones="Зоны качества",
    zones_intro="Полнота данных сильно различается по стране. Каждая запись помечена зоной, а на страницах с неполными данными стоит отметка.",
    zcols=("Зона", "Территория", "Чего ждать"),
    zones=[
        ("A", "Gran Asunción", "Улицы с названиями; объекты — средне; остановки — частично"),
        ("B", "Encarnación / Itapúa", "Улицы с названиями; объекты — слабо, пилотная ручная проверка"),
        ("C", "Ciudad del Este / Alto Paraná", "Улицы с названиями; объекты — слабо"),
        ("D", "Другие города", "Улицы с названиями; объекты — слабо"),
        ("E", "Сельская местность восточного региона", "В основном грунтовые дороги; объекты — точечно"),
        ("F", "Чако", "Объекты — точечно"),
    ],
    zones_note="Территории (департаменты, дистрикты, барио и локалидады) — во всех зонах. Номеров домов в открытых данных мало по всей стране.",
    h_marks="Отметки на страницах",
    marks=[
        ("warn", "badge-warn", "Источники расходятся", "Источники дают разные значения; показан более вероятный вариант."),
        ("info", "badge-note", "Есть тёзка", "В том же городе есть другая улица или место с таким же названием."),
        ("partial", "badge-partial", "Данные неполные для этой зоны", "Объектов в открытых данных здесь заметно меньше, чем на самом деле."),
    ],
    h_none="Чего на сайте нет и почему",
    none=[
        "Страниц отдельных домов: открытого адресного реестра нет, номеров домов в данных мало. Вместо них — страницы улиц и объектов.",
        "Маршрутов и расписаний городского транспорта: открытых данных GTFS по Парагваю нет.",
        "Схемы метро: метро в Парагвае нет.",
        "Почтовых индексов отдельным разделом: индекс, если найден источник, показан на странице барио.",
    ],
),
"es": dict(
    title=f"Sobre los datos: fuentes, licencias y cobertura — {SITE_NAME}",
    description="De dónde provienen los datos de la guía del Paraguay: OpenStreetMap, INE, Overture, Google Open Buildings, registros del MEC y del MSPBS. Licencias, atribución y cobertura por zona.",
    home="Inicio", h1="Sobre los datos",
    lead="La guía se basa en datos abiertos. Aquí explicamos de dónde provienen, en qué condiciones se usan y qué tan completos son en cada parte del país.",
    status="Ya están publicados los territorios según el INE. Lugares, calles y mapa se publicarán en las próximas etapas.",
    h_short="En resumen",
    short=[
        "Este sitio no es una fuente oficial ni está vinculado a organismos del Estado paraguayo.",
        "Cada registro guarda su fuente, licencia, fecha de descarga y zona de calidad (ver abajo).",
        "Si un dato no figura en las fuentes, el campo queda vacío: no lo completamos.",
        "Los datos de OpenStreetMap se guardan en una capa separada de las demás fuentes.",
    ],
    h_sources="Fuentes",
    cols=("Fuente", "Qué usamos", "Licencia", "Fecha de descarga"),
    pending="aún no cargado",
    sources=[
        ("OpenStreetMap (descarga de Geofabrik)", "Mapa base, rutas y calles, lugares, paradas", "ODbL 1.0", "05/10/2026 (datos al 03/10/2026)"),
        ("Instituto Nacional de Estadística (INE), geoportal", "Límites y nómina de territorios: departamentos, distritos, barrios, localidades", "Decreto 4064/2015", "05/10/2026 (capas: 23/03/2026 – 15/09/2026)"),
        ("INE — Censo Nacional de Población y Viviendas 2022", "Población, edad y viviendas por distrito y barrio", "Decreto 4064/2015", "05/10/2026 (publicación 17/12/2025, 13/08/2026)"),
        ("INE — capas de lugares", "Locales educativos, establecimientos de salud públicos, policía, edificios municipales", "Decreto 4064/2015", "05/10/2026 (capas: 14/12/2023 – 05/02/2026)"),
        ("INE — «Vías Paraguay 2022»", "Nombres de calles urbanas", "Decreto 4064/2015", "05/10/2026 (capa: 06/11/2023)"),
        ("Overture Maps — Places", "Lugares (organizaciones), filtrados por nivel de confianza", "CDLA-Permissive 2.0", "05/10/2026 (versión 2026-09-23.1)"),
        ("Google Open Buildings v3 (capa del INE «OPEN_BUILDINGS_PY_1»)", "Contornos de edificios en Encarnación y Gran Asunción donde faltan en OSM: 522 797 contornos con confianza del modelo ≥ 0,70 que no se superponen a edificios de OSM", "CC BY 4.0 (Google); public_domain en los metadatos del INE", "13/10/2026 (capa del INE: 05/01/2024 / 12/03/2026)"),
        ("Valhalla (software libre) con datos de OpenStreetMap", "Rutas en auto y a pie en el mapa", "MIT (software), ODbL 1.0 (datos)", "red de rutas generada el 05/10/2026 desde la descarga de OSM"),
        ("Sitios de instituciones públicas, municipalidades, embajadas y bancos (DNM, MRE, Municipalidades de Encarnación y Asunción, cancillerías de Rusia y Alemania, etc.)", "Sección «Para inmigrantes»: direcciones, horarios, teléfonos y horarios de la terminal de Encarnación, con enlace y fecha en cada registro", "Decreto 4064/2015 (datos públicos del Paraguay); el resto, hechos citados con su fuente", "12/10/2026 (fecha de cada página en su registro)"),
        ("Sección «Transporte»: DNM — «Puestos de Control Migratorio» y OpenStreetMap", "Los 45 puestos de control migratorio (horarios, direcciones y estado, tal como en el sitio de la DNM); aeropuertos y aeródromos, terminales, balsas y estación de tren, según OSM", "Decreto 4064/2015 (DNM); ODbL 1.0 (OSM)", "21/10/2026 (página de la DNM actualizada el 16/10/2026; datos de OSM al 20/10/2026)"),
    ],
    h_not="Qué no usamos",
    not_used=[
        "Google Maps y Street View: solo para verificación visual manual; no se extraen datos.",
        "Catastro del SNC: sin descarga masiva de consultas individuales.",
    ],
    h_attr="Atribución",
    attr=[
        f'Datos del mapa © <a href="{OSM_COPYRIGHT}">colaboradores de OpenStreetMap</a> (OpenStreetMap contributors), licencia ODbL. Las teselas del mapa combinan OSM, INE y Overture, con capas separadas por fuente. ' + _od("es"),
        'Los datos públicos del Paraguay se usan conforme al Decreto 4064/2015 (art. 38) y a la <a href="https://www.ine.gov.py/microdatos/license.php">licencia de uso de la información pública del INE</a>, citando la fuente y la fecha de la última actualización. Su uso no implica respaldo del Estado a este sitio. Los límites del INE son aproximados y no tienen alcance legal.',
        "Overture Maps, con licencia CDLA-Permissive 2.0; Google Open Buildings, con licencia CC BY 4.0.",
    ],
    h_zones="Zonas de calidad",
    zones_intro="La cobertura de los datos varía mucho según la zona. Cada registro lleva su zona, y las páginas con datos incompletos lo indican.",
    zcols=("Zona", "Territorio", "Qué esperar"),
    zones=[
        ("A", "Gran Asunción", "Calles con nombre; lugares: cobertura media; paradas: parcial"),
        ("B", "Encarnación / Itapúa", "Calles con nombre; lugares: cobertura baja, con verificación manual piloto"),
        ("C", "Ciudad del Este / Alto Paraná", "Calles con nombre; lugares: cobertura baja"),
        ("D", "Otras ciudades", "Calles con nombre; lugares: cobertura baja"),
        ("E", "Zonas rurales de la Región Oriental", "Mayormente caminos de tierra; lugares: puntuales"),
        ("F", "Chaco", "Lugares: puntuales"),
    ],
    zones_note="Los territorios (departamentos, distritos, barrios y localidades) cubren todas las zonas. En todo el país hay pocos números de casa en los datos abiertos.",
    h_marks="Indicaciones en las páginas",
    marks=[
        ("warn", "badge-warn", "Las fuentes no coinciden", "Las fuentes dan valores distintos; se muestra el más probable."),
        ("info", "badge-note", "Nombre repetido", "En la misma ciudad hay otra calle o lugar con el mismo nombre."),
        ("partial", "badge-partial", "Datos incompletos en esta zona", "Los datos abiertos registran aquí bastantes menos lugares de los que existen."),
    ],
    h_none="Qué no hay en el sitio y por qué",
    none=[
        "Páginas de casas individuales: no existe un registro abierto de direcciones y hay pocos números de casa en los datos. En su lugar hay páginas de calles y de lugares.",
        "Líneas y horarios del transporte urbano: no hay datos GTFS abiertos del Paraguay.",
        "Plano de metro: Paraguay no tiene metro.",
        "Códigos postales como sección aparte: si se encuentra la fuente, el código figura en la página del barrio.",
    ],
),
}

def build():
    for lang, t in T.items():
        rows = "".join(f'<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>' + (d if d else f'<span class="pending">{t["pending"]}</span>') + '</td></tr>'
                       for a, b, c, d in t["sources"])
        zrows = "".join(f'<tr><td><span class="zone">{z}</span></td><td>{n}</td><td>{d}</td></tr>' for z, n, d in t["zones"])
        marks = "".join(f'<li><span class="badge {cls}">{icon(ic)}{name}</span><span class="desc">{d}</span></li>'
                        for ic, cls, name, d in t["marks"])
        ul = lambda items: "<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>"
        home_href = href_to("home", lang)
        body = f'''<div class="layout"><article class="prose">
  {breadcrumbs([(t["home"], home_href), (t["h1"], None)])}
  <h1 class="page-h1">{t["h1"]}</h1>
  <p class="lead">{t["lead"]}</p>
  <div class="callout">{icon("info")}<span>{t["status"]}</span></div>
  <h2 id="resumen">{t["h_short"]}</h2>
  {ul(t["short"])}
  <h2 id="fuentes">{t["h_sources"]}</h2>
  <div class="table-wrap"><table>
    <thead><tr>{"".join(f"<th scope='col'>{c}</th>" for c in t["cols"])}</tr></thead>
    <tbody>{rows}</tbody>
  </table></div>
  <h2 id="no-usamos">{t["h_not"]}</h2>
  {ul(t["not_used"])}
  <h2 id="atribucion">{t["h_attr"]}</h2>
  {ul(t["attr"])}
  <h2 id="zonas">{t["h_zones"]}</h2>
  <p>{t["zones_intro"]}</p>
  <div class="table-wrap"><table>
    <thead><tr>{"".join(f"<th scope='col'>{c}</th>" for c in t["zcols"])}</tr></thead>
    <tbody>{zrows}</tbody>
  </table></div>
  <p>{t["zones_note"]}</p>
  <h2 id="indicaciones">{t["h_marks"]}</h2>
  <ul class="badge-list">{marks}</ul>
  <h2 id="que-no-hay">{t["h_none"]}</h2>
  {ul(t["none"])}
</article></div>'''
        canon = lambda pid: f"/{lang}/" if pid == "home" else f"/{lang}/" + href_to(pid, lang)
        schema = schema_breadcrumb([(t["home"], canon("home")), (t["h1"], canon("o-dannykh"))])
        page("o-dannykh", lang, t["title"], t["description"], body, schema)

if __name__ == "__main__":
    build()
