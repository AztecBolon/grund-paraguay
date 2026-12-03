#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Карта (этап 3): /ru/karta/ и /es/mapa/.

Разметка по артбордам SofiaMap Map_Desktop / Map_Mobile: слева панель (поиск, «в видимой области»,
рубрики, результаты, карточка, маршрут), справа карта на всю высоту. На мобильном — поиск сверху,
результаты выезжают снизу поверх карты. Вся логика — assets/js/karta.js, стиль карты — assets/js/map-core.js."""
from build import page, icon, href_to, rel, slug, SITE_NAME, DOMAIN

T = {
"ru": dict(
    title=f"Карта Парагвая с поиском — {SITE_NAME}",
    description="Интерактивная карта Парагвая: поиск территорий, улиц, перекрёстков и объектов, рубрики (школы, медицина, аптеки, банки), маршруты. Данные OSM, INE и Overture с указанием источника.",
    h1="Карта Парагвая",
    ph="Территория, улица, перекрёсток или объект",
    search="Искать",
    inview="Искать в видимой области",
    rubrics="Рубрики",
    note="Карта: © OpenStreetMap contributors (ODbL), границы и улицы — INE Paraguay, объекты — также Overture Maps, часть зданий — Google Open Buildings. Границы приблизительные. ",
    about="Об источниках",
    noscript="Для карты нужен JavaScript. Территории можно открыть в разделе «Территории».",
),
"es": dict(
    title=f"Mapa del Paraguay con buscador — {SITE_NAME}",
    description="Mapa interactivo del Paraguay: búsqueda de territorios, calles, cruces y lugares, categorías (escuelas, salud, farmacias, bancos) y rutas. Datos de OSM, INE y Overture con su fuente.",
    h1="Mapa del Paraguay",
    ph="Territorio, calle, cruce o lugar",
    search="Buscar",
    inview="Buscar en el área visible",
    rubrics="Categorías",
    note="Mapa: © OpenStreetMap contributors (ODbL); límites y calles: INE Paraguay; lugares: también Overture Maps; parte de los edificios: Google Open Buildings. Los límites son aproximados. ",
    about="Sobre las fuentes",
    noscript="El mapa necesita JavaScript. Los territorios están en la sección «Territorios».",
),
}

HEAD = ('<link rel="stylesheet" href="{up}../assets/vendor/maplibre-gl.css">\n'
        '<script defer src="{up}../assets/vendor/maplibre-gl.js"></script>\n'
        '<script defer src="{up}../assets/vendor/pmtiles.js"></script>\n'
        '<script defer src="{up}../assets/js/config.js"></script>\n'
        '<script defer src="{up}../assets/js/map-core.js"></script>\n'
        '<script defer src="{up}../assets/js/karta.js"></script>\n')

def build():
    for lang, t in T.items():
        s = slug("karta", lang)
        up = "../" * s.count("/")
        about = rel(s, slug("o-dannykh", lang))
        terr = rel(s, slug("territorii", lang))
        body = f'''<h1 class="visually-hidden">{t["h1"]}</h1>
<div class="mapapp" id="mapapp" data-root="{up}../" data-lang="{lang}">
  <div class="mp-side">
    <div class="mp-top">
      <form class="mp-search" id="mp-form" role="search">
        <span class="mp-sicon" aria-hidden="true">{icon("search")}</span>
        <input id="mp-q" type="search" name="q" placeholder="{t["ph"]}" aria-label="{t["ph"]}" autocomplete="off" enterkeyhint="search">
        <button type="submit" class="mp-go">{t["search"]}</button>
      </form>
      <label class="mp-inview"><input type="checkbox" id="mp-inview"> {t["inview"]}</label>
      <div class="mp-chips" id="mp-chips" role="group" aria-label="{t["rubrics"]}"></div>
    </div>
    <div class="mp-body" id="mp-body" aria-live="polite"><noscript><p class="mp-note">{t["noscript"]} <a href="{terr}">→</a></p></noscript></div>
    <p class="mp-src">{t["note"]}<a href="{about}">{t["about"]}</a></p>
  </div>
  <div class="mp-map" id="mp-map"></div>
</div>'''
        schema = {"@context": "https://schema.org", "@type": "WebPage", "name": t["h1"], "url": f"{DOMAIN}/{lang}/{s[:-len('index.html')]}",
                  "inLanguage": lang}
        page("karta", lang, t["title"], t["description"], body, schema, body_class="map-page", head_extra=HEAD, with_footer=False)

if __name__ == "__main__":
    build()
