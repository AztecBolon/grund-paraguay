#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Главная (этап 0): каркас без чисел.

Главная SofiaMap держится на счётчиках («6 162 улицы»). Данных ещё нет, поэтому
счётчики не показываем и цифр-заглушек не ставим (правило 2 промта). Разделы,
которые ещё не опубликованы, — карточки без ссылки со статусом «Готовится».
Поиск в шапке/hero появится на этапе 3 вместе с индексом."""
from build import page, icon, href_to, DECO, SITE_NAME, DOMAIN, schema_breadcrumb

T = {
"ru": dict(
    title=f"{SITE_NAME} — справочник и карта Парагвая",
    description="Справочник территорий Парагвая, улицы и объекты Энкарнасьона и Большого Асунсьона, карта с поиском и маршрутами. На открытых данных, с источником и датой у каждой записи.",
    h1="Справочник и карта Парагвая",
    lead="Территории всей страны, улицы и объекты Энкарнасьона и Большого Асунсьона, карта с поиском и маршрутами, раздел для тех, кто переезжает. Всё — на открытых данных, с источником и датой у каждой записи.",
    status="Сайт в разработке — разделы появляются по мере публикации данных",
    sections="Разделы справочника",
    soon="Готовится",
    ready="Открыто",
    cards=[
        ("territorii", "Территории", "Департаменты, дистрикты, барио, локалидады и компании — по данным INE."),
        ("obekty", "Улицы и объекты", "Сначала Энкарнасьон и Итапуа, затем Большой Асунсьон."),
        ("karta", "Карта", "Поиск по территориям, улицам и объектам, маршрут на машине и пешком."),
        ("transporte", "Транспорт", "Аэропорты, все погранпереходы, автовокзалы, паромные переправы и поезд."),
        ("immigrantam", "Иммигрантам", "Миграционные и регистрационные офисы, погранпереходы, междугородние автобусы."),
        ("o-dannykh", "О данных", "Источники, лицензии, даты обновления и чего ждать в каждой зоне страны."),
    ],
    principles_label="Как устроены данные",
    principles=[
        ("Источник у каждой записи", "Источник, лицензия и дата обновления хранятся для каждого объекта и показываются на странице."),
        ("Нет факта — пустое поле", "Если данных нет, мы так и пишем. Ничего не дорисовываем и не угадываем."),
        ("Не официальный сайт", "Справочник собран из открытых данных и не связан с государственными органами Парагвая."),
    ],
),
"es": dict(
    title=f"{SITE_NAME} — guía y mapa del Paraguay",
    description="Guía de territorios del Paraguay, calles y lugares de Encarnación y Gran Asunción, mapa con búsqueda y rutas. Con datos abiertos, fuente y fecha en cada registro.",
    h1="Guía y mapa del Paraguay",
    lead="Territorios de todo el país, calles y lugares de Encarnación y Gran Asunción, un mapa con búsqueda y rutas, y una sección para quienes se mudan. Todo con datos abiertos, con fuente y fecha en cada registro.",
    status="Sitio en desarrollo — las secciones se publican a medida que se cargan los datos",
    sections="Secciones de la guía",
    soon="En preparación",
    ready="Disponible",
    cards=[
        ("territorii", "Territorios", "Departamentos, distritos, barrios, localidades y compañías, según datos del INE."),
        ("obekty", "Calles y lugares", "Primero Encarnación e Itapúa; después, Gran Asunción."),
        ("karta", "Mapa", "Búsqueda de territorios, calles y lugares; rutas en auto y a pie."),
        ("transporte", "Transporte", "Aeropuertos, todos los pasos fronterizos, terminales, balsas y tren."),
        ("immigrantam", "Para inmigrantes", "Oficinas de migraciones y registros, pasos fronterizos, ómnibus de larga distancia."),
        ("o-dannykh", "Sobre los datos", "Fuentes, licencias, fechas de actualización y qué esperar en cada zona del país."),
    ],
    principles_label="Cómo funcionan los datos",
    principles=[
        ("Fuente en cada registro", "Cada lugar guarda su fuente, licencia y fecha de actualización, y se muestran en la página."),
        ("Sin dato, campo vacío", "Si no hay datos, lo decimos. No completamos ni adivinamos nada."),
        ("No es un sitio oficial", "La guía se basa en datos abiertos y no está vinculada a organismos del Estado paraguayo."),
    ],
),
}

def build():
    for lang, t in T.items():
        cards = []
        for pid, h, p in t["cards"]:
            target = href_to(pid, lang) if pid in ("o-dannykh", "territorii", "karta", "obekty", "transporte", "immigrantam") else None
            if target and target.endswith("index.html"):
                target = target[:-len("index.html")]
            status = f'<span class="status ready">{t["ready"]}</span>' if target else f'<span class="status">{t["soon"]}</span>'
            inner = f'<span class="ic">{icon(pid)}</span><span><h3>{h}</h3><p>{p}</p>{status}</span>'
            cards.append(f'<a class="hub-card" href="{target}">{inner}</a>' if target else f'<div class="hub-card">{inner}</div>')
        principles = "".join(f'<div class="principle"><b>{h}</b><p>{p}</p></div>' for h, p in t["principles"])
        body = f'''<section class="hero">
  {DECO}
  <div class="hero-inner">
    <h1>{t["h1"]}</h1>
    <p>{t["lead"]}</p>
    <span class="badge badge-note">{icon("info")}{t["status"]}</span>
  </div>
</section>
<div class="layout">
  <h2 class="section-label">{t["sections"]}</h2>
  <div class="hub-grid">
    {"".join(cards)}
  </div>
  <h2 class="section-label">{t["principles_label"]}</h2>
  <div class="principles">{principles}</div>
</div>'''
        schema = [{"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME,
                   "url": f"{DOMAIN}/{lang}/", "inLanguage": lang}]
        page("home", lang, t["title"], t["description"], body, schema)

if __name__ == "__main__":
    build()
