#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Этап 6: раздел «Иммигрантам» / «Para inmigrantes», RU + ES.

Данные — data/curation/inmigrantes.json (собрано вручную, у каждой записи источник и дата) и
data/curation/horarios-terminal-encarnacion.csv (расписание с сайта муниципалитета Энкарнасьона).
Нотариусы (escribanías) и банки — ещё и рубрики городов (pages_ciudad.py), здесь — ссылки на них.

Адреса:
  /ru/immigrantam/                      хаб раздела            /es/inmigrantes/
  /ru/immigrantam/<группа>/             страница группы        /es/inmigrantes/<grupo>/
  /ru/immigrantam/avtobusy/raspisanie-enkarnasion/  расписание автовокзала Энкарнасьона
Правила: адреса, часы и телефоны — как в источнике (по-испански), с датой источника; точка на карте —
из OSM или приблизительно по перекрёстку из адреса (так и подписано); тексты услуг Grund не дублируются —
только ссылки на страницы grandparaguay.com.
"""
import csv, json, os, html
from urllib.parse import quote
from build import LANGS, DOMAIN, page, register, slug, rel, breadcrumbs, schema_breadcrumb, icon, ad_slot

E = html.escape
HERE = os.path.dirname(os.path.abspath(__file__))
CUR = os.path.join(os.path.dirname(os.path.dirname(HERE)), "data", "curation")
DATA = os.path.join(CUR, "inmigrantes.json")

BASE = {"ru": "immigrantam/", "es": "inmigrantes/"}
GROUPS = {  # ключ: (slug ru, slug es, иконка)
    "migraciones": ("migratsionnaya-sluzhba", "migraciones", "immigrantam"),
    "documentos":  ("dokumenty-i-registry", "documentos-y-registros", "o-dannykh"),
    "escribanias": ("notariusy", "escribanias", "obekty"),
    "consulados":  ("konsulstva", "consulados", "territorii"),
    "bancos":      ("banki", "bancos", "obekty"),
    "fronteras":   ("pogranperekhody", "pasos-fronterizos", "border"),
    "transporte":  ("avtobusy", "omnibus", "bus"),
}
GROUP_ORDER = list(GROUPS)
SCHED_SLUG = {"ru": "raspisanie-enkarnasion/", "es": "horarios-encarnacion/"}

# Ссылки на сайт Grund Paraguay: только адрес страницы и короткая подпись, без пересказа услуг.
GRUND = "https://grandparaguay.com"
GRUND_PAGES = {  # page_id Grund: {язык: slug}; без ES-версии — ссылка не ставится на ES-странице
    "uslugi": {"ru": "uslugi.html", "es": "servicios.html"},
    "usluga-residencia": {"ru": "rezidentura.html"},
    "dokumenty": {"ru": "dokumenty-po-programmam.html", "es": "documentos-por-programa.html"},
    "dok-temporal": {"ru": "dokumenty-vremennaya-rezidentura.html", "es": "documentos-residencia-temporal.html"},
    "usluga-compliance": {"ru": "soprovozhdenie-i-komplaens.html", "es": "acompanamiento-y-cumplimiento.html"},
    "usluga-realestate": {"ru": "nedvizhimost-proverka-i-pokupka.html", "es": "verificacion-y-compra-de-inmuebles.html"},
    "usluga-company": {"ru": "otkrytie-kompanii.html", "es": "apertura-de-empresa.html"},
    "banki-perevody": {"ru": "banki-i-perevody.html", "es": "bancos-y-transferencias.html"},
    "viza-vyezd": {"ru": "viza-i-vyezd.html", "es": "visa-y-entrada.html"},
    "kontakty": {"ru": "kontakty.html", "es": "contacto.html"},
}
GRUND_LABEL = {
    "uslugi": ("Все услуги Grund Paraguay", "Todos los servicios de Grund Paraguay"),
    "usluga-residencia": ("Оформление резиденции", None),
    "dokumenty": ("Документы по программам резиденции", "Documentos por programa de residencia"),
    "dok-temporal": ("Документы для временной резиденции", "Documentos para la residencia temporal"),
    "usluga-compliance": ("Сопровождение и комплаенс после переезда", "Acompañamiento y cumplimiento después de mudarse"),
    "usluga-realestate": ("Проверка и покупка недвижимости", "Verificación y compra de inmuebles"),
    "usluga-company": ("Открытие компании", "Apertura de empresa"),
    "banki-perevody": ("Банки, счета и переводы денег", "Bancos, cuentas y transferencias"),
    "viza-vyezd": ("Виза, документы и въезд", "Visa, documentos y entrada"),
    "kontakty": ("Заявка на консультацию", "Solicitar una consulta"),
}
GROUP_GRUND = {
    "hub": ["uslugi", "usluga-residencia", "dokumenty", "kontakty"],
    "migraciones": ["usluga-residencia", "dok-temporal", "dokumenty"],
    "documentos": ["dokumenty", "usluga-compliance", "usluga-company"],
    "escribanias": ["usluga-realestate", "usluga-company"],
    "consulados": ["viza-vyezd", "dokumenty"],
    "bancos": ["banki-perevody", "usluga-compliance"],
    "fronteras": ["viza-vyezd"],
    "transporte": ["viza-vyezd"],
}

def grund_url(pid, lang):
    s = GRUND_PAGES[pid].get(lang)
    return f"{GRUND}/{lang}/{s}" if s else None

T = {
"ru": dict(
    country="Парагвай", hub="Иммигрантам",
    hub_title="Иммигрантам: миграционная служба, документы, погранпереходы и автобусы Парагвая",
    hub_desc="Офисы миграционной службы, регистры и документы, нотариусы, консульства, банки, погранпереходы и междугородние автобусы Парагвая — с адресом, часами и источником у каждой записи.",
    hub_lead="Места, которые нужны тем, кто переезжает в Парагвай: где подать документы на резиденцию и получить карту резидента, куда идти за документами после неё, как пересечь границу и уехать в другой город. Адреса, часы и телефоны — как их публикует источник, с датой. Это справочник, а не юридическая консультация.",
    groups={
        "migraciones": ("Миграционная служба", "Офисы Dirección Nacional de Migraciones: где подают документы на резиденцию и где получают карту резидента."),
        "documentos": ("Документы и регистры", "Удостоверение личности, гражданские акты, реестры собственности, налоговый номер, апостиль."),
        "escribanias": ("Нотариусы (escribanías)", "Escribanías Энкарнасьона и Большого Асунсьона по открытым данным."),
        "consulados": ("Консульства", "Посольства и консульства в Парагвае, к которым чаще обращаются наши читатели."),
        "bancos": ("Банки для иностранцев", "Банки, которые на своём сайте прямо пишут, с какими документами откроют счёт иностранцу."),
        "fronteras": ("Погранпереходы", "Энкарнасьон — Посадас, Сьюдад-дель-Эсте — Фос-ду-Игуасу, Фалькон — Клоринда, аэропорты."),
        "transporte": ("Автовокзалы и междугородние автобусы", "Терминалы Асунсьона, Энкарнасьона и Сьюдад-дель-Эсте, расписание отправлений из Энкарнасьона."),
    },
    group_lead={
        "migraciones": "Dirección Nacional de Migraciones (DNM) — миграционная служба Парагвая: принимает документы на резиденцию и выдаёт карты резидента. Ниже — все её офисы для иностранцев по списку на сайте DNM. Часы — как указаны там.",
        "documentos": "После резиденции иностранцу обычно нужны: удостоверение личности (cédula), гражданские акты, налоговый номер (RUC), иногда — реестр собственности и апостиль. Ниже — где это делают, по данным самих учреждений.",
        "escribanias": "Escribano — нотариус Парагвая: заверяет сделки с недвижимостью, учреждает компании, удостоверяет подписи. Ниже — escribanías из открытых данных (OpenStreetMap, Overture Maps) по городам, где у справочника есть улицы и объекты. Список неполный: в открытых данных есть не все конторы.",
        "consulados": "Посольства и консульства, расположенные в Парагвае. Адрес и контакты — с сайта самого представительства или министерства иностранных дел его страны.",
        "bancos": "Банки, которые прямо пишут на своём сайте, что откроют счёт иностранцу, и с какими документами. Проверили 15 банков 12.10.2026: явно об иностранцах пишут два, и оба требуют парагвайскую резиденцию. Itaú и GNB упоминают нерезидентов в анкетах, но требований к ним не публикуют; у Zeta Banco, BNF и Banco Familiar для базовых и цифровых счетов нужна парагвайская cédula или резиденция. Если банка здесь нет, это не значит, что он откажет, — просто подтверждения на его сайте нет.",
        "fronteras": "Пункты пограничного и миграционного контроля, через которые чаще всего въезжают и выезжают жители Энкарнасьона, Асунсьона и Сьюдад-дель-Эсте. Часы работы — по сайту DNM.",
        "transporte": "Автовокзалы трёх крупнейших городов и опубликованное расписание междугородних отправлений. Расписание меняется — проверяйте у перевозчика перед поездкой.",
    },
    addr="Адрес (как в источнике)", addr2="Второй адрес в источнике", hours="Часы работы", phone="Телефон", email="E-mail", web="Сайт",
    kind="Тип перехода", neighbor="Сопредельный пункт", control="Контроль", city="Город", what="Что здесь делают", docs="Документы (по источнику)",
    point="Точка на карте", pt_osm="по OpenStreetMap", pt_approx="приблизительно — по перекрёстку из адреса", pt_none="не ставим: место однозначно не установлено",
    on_map="Показать на карте", src="Источник", src_date={"modified": "обновлено", "published": "опубликовано", "data": "данные на", "accessed": "проверено"},
    notes={
        "two_addr": "На странице DNM для центрального офиса указаны два адреса. Какой из них основной для приёма — по источнику не ясно; уточняйте перед визитом.",
        "tren_conflict": "Источники расходятся: по DNM пункт контроля работает с понедельника по субботу 07:00–19:00, а по странице муниципалитета Энкарнасьона (08.04.2025) поезд ходит с понедельника по пятницу, 23 рейса в каждую сторону; первый из Энкарнасьона — 6:30, последний — 18:30. В 2026 году поезд несколько раз приостанавливали (новости июня–июля 2026) — проверяйте перед поездкой.",
        "enc_vuelos": "По странице муниципалитета Энкарнасьона (08.04.2025) — 2 рейса в неделю Асунсьон — Энкарнасьон: понедельник 06:00 и пятница 16:00. Более свежего расписания на официальных сайтах мы не нашли.",
        "no_schedule": "Официального расписания отправлений на сайте муниципалитета или терминала мы не нашли (проверено 12.10.2026). Узнавайте у перевозчиков на терминале.",
        "integracion": "С 14.09.2026, по коммюнике смешанной комиссии моста (опубликовано МИД Парагвая 31.08.2026): легковые машины — 07:00–13:00 и только для жителей Сьюдад-дель-Эсте, Президенте-Франко, Эрнандариаса и Фос-ду-Игуасу; водителю и пассажирам нужен документ приграничного жителя (Documento de Tránsito Vecinal Fronterizo). Может ли его получить иностранец с парагвайской резиденцией, по источникам не ясно.",
        "ru_point": "Точка поставлена по перекрёстку из адреса МИД Парагвая (Molas López и San Martín). На карте сайта МИД России отметка стоит примерно в 500 м западнее, в OpenStreetMap — примерно в 200 м юго-восточнее; уточняйте адрес перед визитом.",
        "ua_emb": "Почётное консульство находится в Фраме (департамент Итапуа), а не в самом Энкарнасьоне. Адрес для корреспонденции по МИД Парагвая — Ruta 1, Km 13, San Lorenzo. Посольство Украины, к которому относится Парагвай, — в Буэнос-Айресе.",
        "de_hours": "МИД Парагвая (05.05.2026) указывает этаж 22 и часы «пн, вт, ср, пт 08:00–11:00; чт 13:30–15:00» — немного иначе, чем сайт посольства. Ориентируйтесь на сайт посольства.",
        "two_src_addr": "Источники расходятся: сайт посольства и МИД Парагвая (07.09.2026) дают разные адреса и телефоны. Уточняйте перед визитом.",
        "ident_hours": "На том же сайте полиции на странице «Контакты» часы другие — «с понедельника по понедельник 06:00–18:00». Мы приводим страницу «Часы работы» как более подробную.",
        "dgrp_addr": "На одной странице Poder Judicial два варианта адреса: в тексте — Eusebio Ayala y de la Victoria, на схеме отделений — Eusebio Ayala c/ Capitán Román García. Точку не ставим.",
        "mre_addr": "Источники расходятся: МИД Парагвая называет центральный офис на Alberdi esquina Haedo, а Гаагская конференция (HCCH) и страница полиции — 14 de Mayo между Estrella и Palma. Уточняйте перед визитом.",
        "enc_pdf": "У муниципалитета есть и PDF с расписанием 2023 года — в нём 120 отправлений. Ниже — более свежая таблица со страницы муниципалитета (обновлена 08.04.2025).",
    },
    grund_h="Чем поможет Grund Paraguay", grund_note="Grund Paraguay — компания, которая сопровождает переезд в Парагвай; этот справочник — её проект. Ссылки ведут на сайт компании.",
    disclaimer="Справочник не официальный и не заменяет консультацию. Данные собраны из открытых источников и могут устареть — уточняйте у учреждения перед визитом.",
    open_group="Открыть раздел →", items_n="записей", cities_h="По городам", city_link="{n} {w} — список", census="по переписи 2022 (INE) в дистрикте {n} {w}",
    banks_cities="Все банки и обменники по городам", sched_h="Расписание отправлений из Энкарнасьона",
    sched_title="Расписание автобусов из Энкарнасьона: отправления с автовокзала", sched_desc="{n} ежедневных отправлений с автовокзала Энкарнасьона: время, перевозчик, направление, телефон. По данным муниципалитета Энкарнасьона на {d}.",
    sched_lead="{n} отправлений в сутки с автовокзала Энкарнасьона — так их публикует муниципалитет Энкарнасьона (страница обновлена {d}). Расписание могло измениться: проверяйте у перевозчика перед поездкой.",
    sched_cols=("Время", "Перевозчик", "Направление", "Телефон"), sched_link="Расписание отправлений ({n}) →",
    dest_h="Куда можно уехать", by_dest="{n} {w}",
    empty_group="Пока нет записей, подтверждённых источником.",
    tr_link={"fronteras": "Все пункты пограничного контроля по списку DNM, аэропорты и паромные переправы — в разделе «Транспорт» →",
             "transporte": "Все автовокзалы страны, паромы и поезд — в разделе «Транспорт» →"},
),
"es": dict(
    country="Paraguay", hub="Para inmigrantes",
    hub_title="Para inmigrantes: Migraciones, documentos, pasos fronterizos y ómnibus en Paraguay",
    hub_desc="Oficinas de Migraciones, registros y documentos, escribanías, consulados, bancos, pasos fronterizos y ómnibus de larga distancia del Paraguay, con dirección, horario y fuente de cada dato.",
    hub_lead="Lugares que necesita quien se muda al Paraguay: dónde tramitar la residencia y retirar el carnet, adónde ir después por los demás documentos, cómo cruzar la frontera y viajar a otra ciudad. Direcciones, horarios y teléfonos tal como los publica la fuente, con su fecha. Es una guía, no asesoramiento legal.",
    groups={
        "migraciones": ("Migraciones", "Oficinas de la Dirección Nacional de Migraciones: dónde se tramita la residencia y dónde se retira el carnet."),
        "documentos": ("Documentos y registros", "Cédula, registro civil, registros públicos, RUC y apostilla."),
        "escribanias": ("Escribanías", "Escribanías de Encarnación y el Gran Asunción según datos abiertos."),
        "consulados": ("Consulados", "Embajadas y consulados en Paraguay más consultados por nuestros lectores."),
        "bancos": ("Bancos para extranjeros", "Bancos que indican en su sitio con qué documentos abren una cuenta a extranjeros."),
        "fronteras": ("Pasos fronterizos", "Encarnación–Posadas, Ciudad del Este–Foz de Iguazú, Falcón–Clorinda y aeropuertos."),
        "transporte": ("Terminales y ómnibus de larga distancia", "Terminales de Asunción, Encarnación y Ciudad del Este; horarios de salida desde Encarnación."),
    },
    group_lead={
        "migraciones": "La Dirección Nacional de Migraciones (DNM) recibe las solicitudes de residencia y entrega los carnets. Abajo, todas sus oficinas de admisión de extranjeros según el sitio de la DNM, con el horario publicado allí.",
        "documentos": "Después de la residencia, un extranjero suele necesitar la cédula, actas del registro civil, el RUC y, a veces, registros públicos y apostilla. Abajo, dónde se tramitan, según las propias instituciones.",
        "escribanias": "El escribano certifica compraventas de inmuebles, constituye empresas y certifica firmas. Abajo, escribanías de datos abiertos (OpenStreetMap, Overture Maps) en las ciudades donde la guía tiene calles y lugares. La lista es incompleta.",
        "consulados": "Embajadas y consulados ubicados en Paraguay. Dirección y contacto según el sitio de la propia representación o de la cancillería de su país.",
        "bancos": "Bancos que dicen expresamente en su sitio que abren cuentas a extranjeros, y con qué documentos. Revisamos 15 bancos el 12/10/2026: dos lo dicen expresamente y ambos piden residencia paraguaya. Itaú y GNB mencionan a no residentes en sus formularios, pero no publican requisitos; Zeta Banco, BNF y Banco Familiar piden cédula paraguaya o residencia para cuentas básicas y digitales. Si un banco no figura aquí, no significa que no abra cuentas: solo que su sitio no lo confirma.",
        "fronteras": "Puestos de control migratorio más usados por quienes viven en Encarnación, Asunción y Ciudad del Este. Horarios según el sitio de la DNM.",
        "transporte": "Terminales de las tres ciudades más grandes y el horario publicado de salidas de larga distancia. Los horarios cambian: confirmá con la empresa antes de viajar.",
    },
    addr="Dirección (según la fuente)", addr2="Segunda dirección en la fuente", hours="Horario", phone="Teléfono", email="Correo", web="Sitio web",
    kind="Tipo de paso", neighbor="Limítrofe con", control="Control", city="Ciudad", what="Qué se hace aquí", docs="Documentos (según la fuente)",
    point="Punto en el mapa", pt_osm="según OpenStreetMap", pt_approx="aproximado: cruce de calles de la dirección", pt_none="sin punto: ubicación no confirmada",
    on_map="Ver en el mapa", src="Fuente", src_date={"modified": "actualizado", "published": "publicado", "data": "datos al", "accessed": "consultado"},
    notes={
        "two_addr": "La página de la DNM indica dos direcciones para la sede central; no queda claro cuál es la de atención. Confirmá antes de ir.",
        "tren_conflict": "Las fuentes no coinciden: según la DNM el puesto atiende de lunes a sábado de 07:00 a 19:00; según la Municipalidad de Encarnación (08/04/2025) el tren funciona de lunes a viernes, 23 frecuencias por sentido; primero desde Encarnación 6:30, último 18:30. En 2026 el servicio se suspendió varias veces (noticias de junio y julio de 2026): confirmá antes de viajar.",
        "enc_vuelos": "Según la Municipalidad de Encarnación (08/04/2025): 2 vuelos semanales Asunción–Encarnación, lunes 06:00 y viernes 16:00. No encontramos un horario más reciente en sitios oficiales.",
        "no_schedule": "No encontramos un horario oficial de salidas en el sitio de la Municipalidad ni de la terminal (consultado el 12/10/2026). Consultá a las empresas en la terminal.",
        "integracion": "Desde el 14/09/2026, según el comunicado de la comisión mixta del puente (publicado por el MRE el 31/08/2026): autos particulares de 07:00 a 13:00 y solo para residentes de Ciudad del Este, Presidente Franco, Hernandarias y Foz de Iguazú; el conductor y los pasajeros necesitan el Documento de Tránsito Vecinal Fronterizo. Las fuentes no aclaran si un extranjero con residencia paraguaya puede obtenerlo.",
        "ru_point": "El punto se ubicó en el cruce de la dirección del MRE (Molas López y San Martín). En el mapa del sitio de la Cancillería rusa la marca está unos 500 m al oeste y en OpenStreetMap unos 200 m al sudeste; confirmá la dirección antes de ir.",
        "ua_emb": "El consulado honorario está en Fram (Itapúa), no en Encarnación. Dirección para correspondencia según el MRE: Ruta 1, Km 13, San Lorenzo. La embajada de Ucrania que atiende al Paraguay está en Buenos Aires.",
        "de_hours": "El MRE (05/05/2026) indica piso 22 y horario «L, M, X, V 08:00–11:00; J 13:30–15:00», algo distinto del sitio de la embajada. Guiate por el sitio de la embajada.",
        "two_src_addr": "Las fuentes no coinciden: el sitio de la embajada y el MRE (07/09/2026) dan direcciones y teléfonos distintos. Confirmá antes de ir.",
        "ident_hours": "En la página «Contacto» del mismo sitio el horario es otro («lunes a lunes de 06:00 a 18:00»). Citamos la página «Horario de atención», más detallada.",
        "dgrp_addr": "La misma página del Poder Judicial da dos direcciones: en el texto, Eusebio Ayala y de la Victoria; en el esquema de sedes, Eusebio Ayala c/ Capitán Román García. No ubicamos punto.",
        "mre_addr": "Las fuentes no coinciden: el MRE indica la sede central en Alberdi esquina Haedo; la HCCH y la página de la Policía, en 14 de Mayo entre Estrella y Palma. Confirmá antes de ir.",
        "enc_pdf": "La Municipalidad también publica un PDF con el horario 2023 (120 salidas). Abajo, la tabla más reciente de su página (actualizada el 08/04/2025).",
    },
    grund_h="Cómo ayuda Grund Paraguay", grund_note="Grund Paraguay acompaña mudanzas al Paraguay; esta guía es un proyecto de la empresa. Los enlaces llevan a su sitio.",
    disclaimer="Esta guía no es oficial ni reemplaza el asesoramiento profesional. Los datos provienen de fuentes abiertas y pueden cambiar: confirmá con la institución antes de ir.",
    open_group="Abrir sección →", items_n="registros", cities_h="Por ciudad", city_link="{n} {w} — lista", census="según el Censo 2022 (INE), el distrito tiene {n} {w}",
    banks_cities="Todos los bancos y casas de cambio por ciudad", sched_h="Salidas desde Encarnación",
    sched_title="Horarios de ómnibus desde Encarnación: salidas de la terminal", sched_desc="{n} salidas diarias desde la terminal de Encarnación: hora, empresa, destino y teléfono. Según la Municipalidad de Encarnación al {d}.",
    sched_lead="{n} salidas diarias desde la Terminal de Ómnibus de Encarnación, tal como las publica la Municipalidad de Encarnación (página actualizada el {d}). Los horarios pueden haber cambiado: confirmá con la empresa.",
    sched_cols=("Hora", "Empresa", "Destino", "Teléfono"), sched_link="Horarios de salida ({n}) →",
    dest_h="Destinos", by_dest="{n} {w}",
    empty_group="Todavía no hay registros confirmados por una fuente.",
    tr_link={"fronteras": "Todos los puestos de control migratorio de la DNM, aeropuertos y balsas, en la sección «Transporte» →",
             "transporte": "Todas las terminales del país, balsas y tren, en la sección «Transporte» →"},
),
}
CITY_RU = {"asuncion": "Асунсьон", "encarnacion": "Энкарнасьон"}

def plural(n, lang, forms_ru=("запись", "записи", "записей"), es=("registro", "registros")):
    if lang != "ru":
        return es[0] if n == 1 else es[1]
    n10, n100 = n % 10, n % 100
    return forms_ru[0] if n10 == 1 and n100 != 11 else (forms_ru[1] if 2 <= n10 <= 4 and not 12 <= n100 <= 14 else forms_ru[2])

def fdate(d, lang):
    p = d.split("-")
    return (".".join(reversed(p)) if lang == "ru" else "/".join(reversed(p)))

def gslug(g, lang):
    return BASE[lang] + (GROUPS[g][0] if lang == "ru" else GROUPS[g][1]) + "/index.html"

def load():
    return json.load(open(DATA, encoding="utf-8"))

def load_sched():
    with open(os.path.join(CUR, "horarios-terminal-encarnacion.csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))

def register_all():
    register("immigrantam", {l: BASE[l] + "index.html" for l in LANGS})
    for g in GROUPS:
        register(f"im:{g}", {l: gslug(g, l) for l in LANGS})
    register("im:sched-enc", {l: gslug("transporte", l)[:-10] + SCHED_SLUG[l] + "index.html" for l in LANGS})

# ---------------------------------------------------------------- проекция мини-карты страны (как Proj в prepare_site_territorios)
class CountryProj:
    def __init__(self, recs, W=320, pad=0.04):
        import math
        bbs = [r["bbox"] for r in recs.values() if r.get("level") == "departamento" and r.get("bbox")]
        x0 = min(b[0] for b in bbs); y0 = min(b[1] for b in bbs); x1 = max(b[2] for b in bbs); y1 = max(b[3] for b in bbs)
        dx, dy = x1 - x0, y1 - y0
        x0 -= dx * pad; x1 += dx * pad; y0 -= dy * pad; y1 += dy * pad
        self.k = math.cos(math.radians((y0 + y1) / 2)); self.x0, self.y1 = x0, y1
        self.s = W / ((x1 - x0) * self.k); self.H = round((y1 - y0) * self.s, 1)
    def __call__(self, lon, lat):
        return round((lon - self.x0) * self.k * self.s, 1), round((self.y1 - lat) * self.s, 1)

# ---------------------------------------------------------------- куски
def src_line(ids, P, lang):
    t = T[lang]; out = []
    for i in ids:
        s = P["sources"][i]
        out.append(f'<a href="{E(s["url"])}" rel="nofollow noopener" target="_blank">{E(s["title"])}</a>'
                   f' <span class="muted">({t["src_date"][s.get("date_kind", "accessed")]} {fdate(s["date"], lang)})</span>')
    return "; ".join(out)

def city_label(c, lang, recs_city):
    if c in recs_city:
        d = recs_city[c]
        return d.get("name_ru") if lang == "ru" and d.get("name_ru") else d["name"]
    return c

def item_card(x, P, lang, ps, recs_city):
    t = T[lang]
    rows = []
    if x.get("city") and x["city"] != "—": rows.append((t["city"], E(city_label(x["city"], lang, recs_city))))
    if x.get("what_" + lang): rows.append((t["what"], E(x["what_" + lang])))
    if x.get("kind"): rows.append((t["kind"], E(x["kind"])))
    if x.get("neighbor"): rows.append((t["neighbor"], E(x["neighbor"])))
    if x.get("addr"): rows.append((t["addr"], E(x["addr"])))
    if x.get("addr2"): rows.append((t["addr2"], E(x["addr2"])))
    if x.get("hours"): rows.append((t["hours"], E(x["hours"])))
    if x.get("control"): rows.append((t["control"], E(x["control"])))
    if x.get("docs"): rows.append((t["docs"], E(x["docs"])))
    if x.get("phone"): rows.append((t["phone"], E(x["phone"])))
    if x.get("email"): rows.append((t["email"], E(x["email"])))
    if x.get("web"):
        w = x["web"]
        rows.append((t["web"], f'<a href="{E(w)}" rel="nofollow noopener" target="_blank">{E(w.split("//")[-1].rstrip("/"))}</a>'))
    if x.get("loc"):
        karta = slug("karta", lang)
        pt = t["pt_osm"] if x["loc"] == "osm" else t["pt_approx"]
        osm = f' · <a href="https://www.openstreetmap.org/{x["osm"]}" rel="nofollow">OSM</a>' if x.get("osm") else ""
        rows.append((t["point"], f'{x["lat"]}, {x["lon"]} <span class="muted">({pt}{osm})</span> · '
                                 f'<a href="{rel(ps, karta)}?ll={x["lon"]},{x["lat"]}&amp;n={quote(x["name"])}">{t["on_map"]}</a>'))
    elif not x.get("nopoint"):
        rows.append((t["point"], f'<span class="muted">{t["pt_none"]}</span>'))
    rows.append((t["src"], src_line(x["src"], P, lang)))
    note = f'<p class="badge-src single">{t["notes"][x["note"]]}</p>' if x.get("note") else ""
    extra = ""
    if x.get("schedule"):
        n = len(load_sched())
        extra = f'<p><a href="{rel(ps, slug("im:sched-enc", lang))}">{t["sched_link"].format(n=n)}</a></p>'
    return (f'<section class="card" id="{x["id"]}"><h2>{E(x["name"])}</h2><div class="table-wrap"><table class="kv kv-text">'
            + "".join(f"<tr><th scope='row'>{a}</th><td>{b}</td></tr>" for a, b in rows) + f"</table></div>{note}{extra}</section>")

def grund_block(key, lang):
    t = T[lang]
    lis = []
    for pid in GROUP_GRUND[key]:
        u = grund_url(pid, lang)
        lab = GRUND_LABEL[pid][0 if lang == "ru" else 1]
        if u and lab:
            lis.append(f'<li><a href="{u}" rel="noopener">{lab}</a></li>')
    if not lis:
        return ""
    return f'<section class="card grund"><h2>{t["grund_h"]}</h2><ul class="near">{"".join(lis)}</ul><p class="muted">{t["grund_note"]}</p></section>'

def map_card_country(lang, ps, pts, proj, maps):
    """Мини-карта страны с точками группы + интерактивная карта по кнопке (terr-map.js)."""
    if not pts:
        return ""
    import pages_ciudad
    mp = maps["PY"]
    up_root = "../" * ps.count("/") + "../"
    circles = "".join(f'<circle cx="{proj(x["lon"], x["lat"])[0]}" cy="{proj(x["lon"], x["lat"])[1]}" r="3.2" class="mm-pt"/>' for x in pts)
    svg = (f'<svg class="minimap" viewBox="0 0 {mp["w"]} {mp["h"]}" role="img" aria-label="{"Точки на карте Парагвая" if lang == "ru" else "Puntos en el mapa del Paraguay"}">'
           f'<image href="{up_root}assets/maps/PY.svg" x="0" y="0" width="{mp["w"]}" height="{mp["h"]}"/>{circles}</svg>')
    geo = {"type": "FeatureCollection", "features": [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [x["lon"], x["lat"]]}, "properties": {}} for x in pts]}
    lons = [x["lon"] for x in pts]; lats = [x["lat"] for x in pts]
    bbox = [min(lons) - .02, min(lats) - .02, max(lons) + .02, max(lats) + .02]
    t = pages_ciudad.T[lang]
    return (f'<div class="card mapcard" data-terr-map data-root="{up_root}" data-bbox="{json.dumps(bbox)}">'
            f'<script type="application/geo+json">{json.dumps(geo, separators=(",", ":"))}</script>'
            f'<h2>{t["map_h"]}</h2><div class="tm-holder">{svg}</div>'
            f'<div class="tm-actions"><button type="button" class="tm-open">{t["map_btn"]}</button></div></div>')

# ---------------------------------------------------------------- сборка
def build(recs, maps):
    P = load()
    proj = CountryProj(recs)
    assert abs(proj.H - maps["PY"]["h"]) < 0.2, (proj.H, maps["PY"]["h"])   # та же проекция, что у PY.svg
    import pages_ciudad
    recs_city = {}
    for c in pages_ciudad.CITIES:
        d = pages_ciudad.city_data(c)
        if d:
            recs_city[c] = recs[d["meta"]["districts"][0]]
    items = P["items"]
    n = 0
    for lang in LANGS:
        t = T[lang]
        hub = slug("immigrantam", lang)
        # ---------- хаб
        cards = []
        for g in GROUP_ORDER:
            h, p = t["groups"][g]
            cnt = len([x for x in items if x["group"] == g])
            if g == "escribanias":
                cnt = sum(len([o for o in pages_ciudad.city_data(c)["objects"] if o["rubric"] == "escribanias"]) for c in recs_city)
            cards.append(f'<a class="hub-card" href="{rel(hub, slug(f"im:{g}", lang))}"><span class="ic">{icon(GROUPS[g][2])}</span>'
                         f'<span><h3>{h}</h3><p>{p}</p><span class="status ready">{cnt} {plural(cnt, lang)}</span></span></a>')
        body = (f'<div class="layout">{breadcrumbs([(t["country"], rel(hub, slug("home", lang))), (t["hub"], None)])}'
                f'<h1 class="page-h1">{t["hub"]}</h1><p class="lead">{t["hub_lead"]}</p>'
                f'<div class="hub-grid">{"".join(cards)}</div>{grund_block("hub", lang)}{ad_slot(lang, "hub")}'
                f'<p class="muted">{t["disclaimer"]}</p></div>')
        page("immigrantam", lang, E(t["hub_title"]), E(t["hub_desc"]), body,
             schema_breadcrumb([(t["country"], f"/{lang}/"), (t["hub"], f"/{lang}/{hub[:-10]}")]), nav_active="immigrantam")
        n += 1
        # ---------- группы
        for g in GROUP_ORDER:
            ps = slug(f"im:{g}", lang)
            h, p = t["groups"][g]
            gi = [x for x in items if x["group"] == g]
            main = ""
            if g == "escribanias":
                rows = []
                for c, dist in recs_city.items():
                    d = pages_ciudad.city_data(c)
                    k = len([o for o in d["objects"] if o["rubric"] == "escribanias"])
                    if not k:
                        continue
                    cu = d["meta"].get("census_units", {}).get("escribanias")
                    nm = dist.get("name_ru") if lang == "ru" and dist.get("name_ru") else dist["name"]
                    rows.append((k, f'<li><b>{E(nm)}</b> — <a href="{rel(ps, slug(f"c:{c}:r:escribanias", lang))}">{t["city_link"].format(n=k, w=plural(k, lang, ("контора", "конторы", "контор"), ("escribanía", "escribanías")))}</a>'
                                    + (f' <span class="muted">· {t["census"].format(n=cu, w=plural(cu, lang, ("нотариальная контора", "нотариальные конторы", "нотариальных контор"), ("escribanía", "escribanías")))}</span>' if cu else "") + "</li>"))
                main = f'<section class="card"><h2>{t["cities_h"]}</h2><ul class="near">{"".join(r for _, r in sorted(rows, key=lambda z: -z[0]))}</ul></section>'
            if g == "bancos":
                lis = []
                for c, dist in recs_city.items():
                    d = pages_ciudad.city_data(c)
                    if any(o["rubric"] == "bancos" for o in d["objects"]):
                        nm = dist.get("name_ru") if lang == "ru" and dist.get("name_ru") else dist["name"]
                        lis.append(f'<li><a href="{rel(ps, slug(f"c:{c}:r:bancos", lang))}">{E(nm)}</a></li>')
                main_b = f'<section class="card"><h2>{t["banks_cities"]}</h2><ul class="cols">{"".join(lis)}</ul></section>'
            if g in t["tr_link"]:
                tk = "frontera" if g == "fronteras" else "terminal"
                main += f'<section class="card"><p><a href="{rel(ps, slug(f"tr:{tk}", lang))}">{t["tr_link"][g]}</a></p></section>'
            cards = "".join(item_card(x, P, lang, ps, recs_city) for x in gi)
            if not gi and g not in ("escribanias",):
                cards = f'<section class="card"><p class="muted">{t["empty_group"]}</p></section>'
            if g == "bancos":
                cards += main_b
            pts = [x for x in gi if x.get("loc")]
            aside = map_card_country(lang, ps, pts, proj, maps) + ad_slot(lang, "aside")
            body = f'''<div class="layout terr">
  {breadcrumbs([(t["country"], rel(ps, slug("home", lang))), (t["hub"], rel(ps, hub)), (h, None)])}
  <header class="terr-head"><h1 class="page-h1">{h}</h1><p class="lead">{t["group_lead"][g]}</p></header>
  <div class="terr-grid"><div class="terr-main">{main}{cards}{grund_block(g, lang)}<p class="muted">{t["disclaimer"]}</p></div><aside class="terr-aside">{aside}</aside></div>
</div>'''
            ld = [schema_breadcrumb([(t["country"], f"/{lang}/"), (t["hub"], f"/{lang}/{hub[:-10]}"), (h, f"/{lang}/{ps[:-10]}")])]
            for x in gi:
                if x.get("loc"):
                    ld.append({"@context": "https://schema.org", "@type": "Place", "name": x["name"], "url": f"{DOMAIN}/{lang}/{ps[:-10]}#{x['id']}",
                               "geo": {"@type": "GeoCoordinates", "latitude": x["lat"], "longitude": x["lon"]}})
            title = f'{h} — {"Парагвай" if lang == "ru" else "Paraguay"}: {p.rstrip(".")}'
            page(f"im:{g}", lang, E(title[:110]), E(p), body, ld, nav_active="immigrantam",
                 head_extra='<script defer src="{up}../assets/js/terr-map.js"></script>\n' if pts else "")
            n += 1
        # ---------- расписание Энкарнасьона
        S = load_sched()
        src = P["sources"]["enc_transporte"]
        ps = slug("im:sched-enc", lang)
        from collections import Counter
        dest = Counter(r["destino"] for r in S)
        drows = "".join(f'<li>{E(d.title())} <span class="muted">· {t["by_dest"].format(n=v, w=plural(v, lang, ("рейс", "рейса", "рейсов"), ("salida", "salidas")))}</span></li>' for d, v in dest.most_common())
        trs = "".join(f'<tr><td>{E(r["horario"])}</td><td>{E(r["empresa"])}</td><td>{E(r["destino"])}</td><td>{E(r["telefono"])}</td></tr>' for r in S)
        cols = "".join(f"<th scope='col'>{c}</th>" for c in t["sched_cols"])
        gtr = t["groups"]["transporte"][0]
        body = f'''<div class="layout">
  {breadcrumbs([(t["country"], rel(ps, slug("home", lang))), (t["hub"], rel(ps, hub)), (gtr, rel(ps, slug("im:transporte", lang))), (t["sched_h"], None)])}
  <h1 class="page-h1">{t["sched_h"]}</h1><p class="lead">{t["sched_lead"].format(n=len(S), d=fdate(src["date"], lang))}</p>
  <section class="card"><h2>{t["dest_h"]}</h2><ul class="cols">{drows}</ul></section>
  <section class="card"><div class="table-wrap"><table class="sched"><thead><tr>{cols}</tr></thead><tbody>{trs}</tbody></table></div>
  <p class="muted">{t["src"]}: {src_line(["enc_transporte"], P, lang)}</p></section>
  {grund_block("transporte", lang)}<p class="muted">{t["disclaimer"]}</p>
</div>'''
        page("im:sched-enc", lang, E(t["sched_title"]), E(t["sched_desc"].format(n=len(S), d=fdate(src["date"], lang))), body,
             schema_breadcrumb([(t["country"], f"/{lang}/"), (t["hub"], f"/{lang}/{hub[:-10]}"), (gtr, f"/{lang}/{slug('im:transporte', lang)[:-10]}"), (t["sched_h"], f"/{lang}/{ps[:-10]}")]),
             nav_active="immigrantam")
        n += 1
    build_dev_preview()
    print(f"inmigrantes: {n} страниц")

def build_dev_preview():
    """site/_dev/reklama.html — где появятся рекламные блоки, если включить AD_SLOTS (noindex, вне sitemap)."""
    from build import ROOT
    blocks = ad_slot("ru", "hub", force=True) + ad_slot("ru", "aside", force=True)
    html_ = f'''<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Места под рекламу — предпросмотр</title><link rel="stylesheet" href="../assets/css/style.css"></head>
<body><div class="layout terr"><h1 class="page-h1">Места под рекламный блок</h1>
<p class="lead">Служебная страница. Блок выводится, только если в build.py включить AD_SLOTS = True. Места: (1) хаб «Иммигрантам» под карточками разделов;
(2) боковая колонка страниц разделов «Иммигрантам», страниц улиц и объектов — под картой. Содержание блока — решение заказчика.</p>
<div class="terr-grid"><div class="terr-main"><section class="card"><h2>Основной контент страницы</h2><p class="muted">…</p></section>{ad_slot("ru", "hub", force=True)}</div>
<aside class="terr-aside"><div class="card"><h2>На карте</h2><p class="muted">мини-карта</p></div>{ad_slot("ru", "aside", force=True)}</aside></div></div></body></html>'''
    os.makedirs(os.path.join(ROOT, "_dev"), exist_ok=True)
    with open(os.path.join(ROOT, "_dev", "reklama.html"), "w", encoding="utf-8") as f:
        f.write(html_)
