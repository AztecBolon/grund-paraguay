#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Сборка статического сайта «Карта Парагвая» (map.grandparaguay.com), RU + ES.

Устроено по образцу build.py сайта Grund Paraguay: общие помощники (slug/href_to,
шапка, подвал, page()) здесь, каждая группа страниц — свой pages_*.py, выход —
на уровень выше build-scripts/ (корень site/). Отличия от Grund:
  - есть общий раннер build_all.py (одна команда сборки);
  - флаг INDEXING: False ставит всем страницам noindex,follow (сейчас True);
  - шрифты самохостятся (assets/fonts), без Google Fonts — см. FONT_FACES ниже.
"""
import os, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # корень site/

# Рабочее имя — решение по имени и знаку ещё открыто (vnedrenie-karta-etap-0.md).
# Меняется здесь, во всех страницах и в sitemap подхватывается автоматически.
SITE_NAME = "Paraguay Map"
WORD_A, WORD_B = "Paraguay", "Map"     # вордмарк: WORD_B — акцентным цветом, как «Sofia<em>Map</em>»
DOMAIN = "https://map.grandparaguay.com"
LANGS = ["ru", "es"]
DEFAULT_LANG = "es"   # x-default и запасной язык корневого редиректа — на согласование
INDEXING = True       # False — все страницы noindex,follow (решение 05.10.2026: не закрываем, сайт пока не публикуется)
BUILD_DATE = "2026-10-05"

# ------------------------------------------------------------------ slugs ----
# Служебные страницы — свой slug на каждом языке (как у Grund). Страницы территорий
# (этап 2) получат общие slug'и из оригинальных названий: /ru/itapua/encarnacion/.
SLUGS = {
    "home":      {"ru": "index.html",    "es": "index.html"},
    "o-dannykh": {"ru": "o-dannykh.html", "es": "sobre-los-datos.html"},
    "territorii": {"ru": "territorios/index.html", "es": "territorios/index.html"},
    "karta":     {"ru": "karta/index.html", "es": "mapa/index.html"},
    "obekty":    {"ru": "calles-y-lugares/index.html", "es": "calles-y-lugares/index.html"},
    "immigrantam": {"ru": "immigrantam/index.html", "es": "inmigrantes/index.html"},
    "transporte": {"ru": "transport/index.html", "es": "transporte/index.html"},
}

# Пункты меню видны, только когда раздел опубликован (решение этапа 0, п.7).
# Полный порядок: home, territorii, obekty, karta, transporte, immigrantam, o-dannykh.
NAV_ORDER = ["home", "territorii", "obekty", "karta", "transporte", "immigrantam", "o-dannykh"]

NAV_LABELS = {
    "ru": {"home": "Главная", "territorii": "Территории", "obekty": "Улицы и объекты",
           "karta": "Карта", "transporte": "Транспорт", "immigrantam": "Иммигрантам", "o-dannykh": "О данных"},
    "es": {"home": "Inicio", "territorii": "Territorios", "obekty": "Calles y lugares",
           "karta": "Mapa", "transporte": "Transporte", "immigrantam": "Para inmigrantes", "o-dannykh": "Sobre los datos"},
}
LANG_LABEL = {"ru": "RU", "es": "ES"}
SKIP_LABEL = {"ru": "Перейти к содержанию", "es": "Ir al contenido"}
MENU_LABEL = {"ru": "Меню", "es": "Menú"}
TAGLINE = {"ru": "Справочник и карта Парагвая", "es": "Guía y mapa del Paraguay"}

FOOTER_NOTE = {
    "ru": "Справочник на основе открытых данных. Не является официальным источником и не связан с государственными органами Парагвая.",
    "es": "Guía basada en datos abiertos. No es una fuente oficial ni está vinculada a organismos del Estado paraguayo.",
}
FOOTER_SECTIONS = {"ru": "Разделы", "es": "Secciones"}
FOOTER_ABOUT = {"ru": "О проекте", "es": "Sobre el proyecto"}
FOOTER_STATUS = {
    "ru": "Сайт в разработке: разделы появляются по мере публикации данных.",
    "es": "Sitio en desarrollo: las secciones se publican a medida que se cargan los datos.",
}

# ------------------------------------------------------------------ icons ----
# Сетка 24px, обводка 1.75 — как в стилевой системе SofiaMap.
def _svg(body):
    return ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + body + '</svg>')

ICONS = {
    "mark":        _svg('<path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/><path d="M8.6 10.2c1.1-.9 2.3-.9 3.4 0s2.3.9 3.4 0"/>'),
    "territorii":  _svg('<path d="M4 6.5 9 4l6 2.5L20 4v13.5L15 20l-6-2.5L4 20z"/><path d="M9 4v13.5M15 6.5V20"/>'),
    "obekty":      _svg('<path d="M3 20h18"/><path d="M5 20V9l7-5 7 5v11"/><path d="M10 20v-5h4v5"/>'),
    "karta":       _svg('<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.3-4.3"/><path d="M11 8v6M8 11h6"/>'),
    "immigrantam": _svg('<rect x="4" y="3.5" width="16" height="17" rx="2"/><circle cx="12" cy="10" r="3"/><path d="M8 16.5h8"/>'),
    "o-dannykh":   _svg('<ellipse cx="12" cy="6" rx="7" ry="2.5"/><path d="M5 6v6c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5V6"/><path d="M5 12v6c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5v-6"/>'),
    "border":      _svg('<path d="M12 3v18"/><path d="M4 8h5M15 8h5M4 16h5M15 16h5"/><path d="m7 5-3 3 3 3M17 13l3 3-3 3"/>'),
    "bus":         _svg('<rect x="5" y="3.5" width="14" height="14" rx="2.5"/><path d="M5 11h14M8 20v-2.5M16 20v-2.5"/><circle cx="8.5" cy="14.3" r=".6"/><circle cx="15.5" cy="14.3" r=".6"/>'),
    "ferry":       _svg('<path d="M3 18c1.5 1 3 1 4.5 0s3-1 4.5 0 3 1 4.5 0 3-1 4.5 0"/><path d="M5 15 4 11h16l-1 4"/><path d="M8 11V7h8v4M12 7V4"/>'),
    "plane":       _svg('<path d="M10.5 13.5 4 16v-2l6.5-4.5V5a1.5 1.5 0 0 1 3 0v4.5L20 14v2l-6.5-2.5V18l2 1.5V21L12 20l-3.5 1v-1.5l2-1.5z"/>'),
    "train":       _svg('<rect x="6" y="3.5" width="12" height="13" rx="3"/><path d="M6 10.5h12M9 20l1.5-3.5M15 20l-1.5-3.5"/><circle cx="9.5" cy="13.5" r=".6"/><circle cx="14.5" cy="13.5" r=".6"/>'),
    "transporte":  _svg('<rect x="5" y="3.5" width="14" height="14" rx="2.5"/><path d="M5 11h14M8 20v-2.5M16 20v-2.5"/><circle cx="8.5" cy="14.3" r=".6"/><circle cx="15.5" cy="14.3" r=".6"/>'),
    "warn":        _svg('<path d="M12 3 2 20h20L12 3z"/><path d="M12 10v4M12 17.5h.01"/>'),
    "search":      _svg('<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.3-4.3"/>'),
    "info":        _svg('<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 8v.01"/>'),
    "partial":     _svg('<circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor" stroke="none" opacity=".35"/>'),
}

def icon(name):
    return ICONS[name]

# ------------------------------------------------------------------ рекламный блок (этап 6)
# Место под рекламу по макету SofiaMap: на хабе «Иммигрантам», в боковой колонке страниц разделов,
# улиц и объектов. Содержание — решение заказчика; пока AD_SLOTS = False блок не выводится вовсе
# (никаких пустых рамок и «реклама скоро»). Предпросмотр мест — site/_dev/reklama.html.
AD_SLOTS = False
AD_LABEL = {"ru": "Реклама", "es": "Publicidad"}

def ad_slot(lang, where="aside", force=False):
    if not (AD_SLOTS or force):
        return ""
    return (f'<aside class="ad-slot ad-{where}" aria-label="{AD_LABEL[lang]}"><span class="ad-label">{AD_LABEL[lang]}</span>'
            f'<div class="ad-body" data-ad-slot="{where}"></div></aside>')

# Декоративный мотив вместо силуэта Софии: абстрактные холмы и излучина реки.
# Без госсимволики; только фон шапки главной и подвала (как правило SofiaMap).
DECO = ('<svg class="deco" viewBox="0 0 1200 140" preserveAspectRatio="none" aria-hidden="true">'
        '<path d="M0 140V96c80-18 150-30 240-14s170 22 260-6 180-40 280-16 190 40 290 20 100-26 130-30v90z" fill="currentColor"/>'
        '<path d="M0 118c120 6 210-16 320-6s200 24 300 4 210-34 330-16 180 22 250 10" fill="none" stroke="currentColor" stroke-width="3" opacity=".9"/>'
        '</svg>')

# ------------------------------------------------------------------- fonts ---
# Самохостинг (OFL): Manrope — заголовки, Golos Text — текст. Golos Text не содержит
# гуаранийских ẽ ĩ ũ ỹ, у Manrope нет комбинирующей тильды (g̃) и знака пусо (ʼ) —
# эти символы берутся из подмножества Noto Sans «PY Guarani» (проверено по cmap, 05.10.2026).
RANGES = {
    "latin": "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD",
    "latin-ext": "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF",
    "cyrillic": "U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116",
    "vietnamese": "U+0102-0103,U+0110-0111,U+0128-0129,U+0168-0169,U+01A0-01A1,U+01AF-01B0,U+0300-0301,U+0303-0304,U+0308-0309,U+0323,U+0329,U+1EA0-1EF9,U+20AB",
}
FONT_FILES = [("Manrope", "manrope", w, s) for w in (600, 700, 800) for s in ("latin", "latin-ext", "cyrillic", "vietnamese")] + \
             [("Golos Text", "golos-text", w, s) for w in (400, 500, 600, 700) for s in ("latin", "latin-ext", "cyrillic")]

def font_faces_css():
    out = []
    for fam, f, w, s in FONT_FILES:
        out.append(f"@font-face{{font-family:'{fam}';font-style:normal;font-weight:{w};font-display:swap;"
                   f"src:url(../fonts/{f}-{s}-{w}-normal.woff2) format('woff2');unicode-range:{RANGES[s]};}}")
    for w in (400, 700):
        out.append(f"@font-face{{font-family:'PY Guarani';font-weight:{w};font-display:swap;"
                   f"src:url(../fonts/py-guarani-{w}.woff) format('woff');"
                   f"unicode-range:U+0128-0129,U+0168-0169,U+0303,U+1EBC-1EBD,U+1EF8-1EF9;}}")
    out.append("@font-face{font-family:'PY Guarani';font-weight:100 900;font-display:swap;"
               "src:url(../fonts/py-puso-400.woff) format('woff');unicode-range:U+02BC;}")
    return "\n".join(out)

# ------------------------------------------------------------------ helpers --
def slug(page_id, lang):
    return SLUGS[page_id].get(lang)

def href_to(page_id, lang, from_lang=None):
    s = slug(page_id, lang)
    if s is None:
        return None
    if from_lang is None or from_lang == lang:
        return s
    return f"../{lang}/{s}"

def brand_html(cls="brand"):
    return (f'<span class="mark">{icon("mark")}</span>'
            f'<span class="word">{WORD_A}<em>{WORD_B}</em></span>')

def pretty(s):
    """index.html → каталог: «itapua/index.html» → «itapua/», «index.html» → «»."""
    return s[:-len("index.html")] if s.endswith("index.html") else s

def rel(from_slug, to_slug):
    """Относительная ссылка между двумя страницами одного языка (slug'и от папки языка)."""
    up = "../" * from_slug.count("/")
    target = pretty(to_slug)
    return (up + target) or "./"

def header(lang, active_id, up="", page_id=None):
    links = []
    for pid in NAV_ORDER:
        t = href_to(pid, lang)
        if t is None:
            continue
        cur = ' aria-current="page"' if pid == active_id else ''
        links.append(f'<li><a href="{up}{pretty(t) or "./"}"{cur}>{NAV_LABELS[lang][pid]}</a></li>')
    langs = []
    for l in LANGS:
        t = href_to(page_id or active_id, l, from_lang=lang)
        if t is None:
            continue
        cur = ' aria-current="true"' if l == lang else ''
        langs.append(f'<a href="{up}{pretty(t) or "./"}" hreflang="{l}" lang="{l}"{cur}>{LANG_LABEL[l]}</a>')
    return f'''<a class="skip-link" href="#main">{SKIP_LABEL[lang]}</a>
<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="{up}{pretty(href_to('home', lang)) or './'}" aria-label="{SITE_NAME} — {TAGLINE[lang]}">{brand_html()}</a>
    <button class="nav-toggle" aria-label="{MENU_LABEL[lang]}" aria-expanded="false" aria-controls="mainnav">
      <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
    </button>
    <nav class="site-nav" id="mainnav" aria-label="{MENU_LABEL[lang]}"><ul>
      {"".join(links)}
    </ul></nav>
    <div class="lang-switch" aria-label="Idioma / Язык">{"".join(langs)}</div>
  </div>
</header>'''

def footer(lang, up=""):
    items = "".join(f'<li><a href="{up}{pretty(href_to(p, lang)) or "./"}">{NAV_LABELS[lang][p]}</a></li>' for p in NAV_ORDER)
    return f'''<footer class="site-footer">
  {DECO}
  <div class="footer-inner">
    <div>
      <div class="footer-brand">{WORD_A}<em>{WORD_B}</em></div>
      <p class="footer-note">{FOOTER_NOTE[lang]}</p>
    </div>
    <div>
      <h2 class="footer-h">{FOOTER_SECTIONS[lang]}</h2>
      <ul>{items}</ul>
    </div>
    <div>
      <h2 class="footer-h">{FOOTER_ABOUT[lang]}</h2>
      <p class="footer-note">{FOOTER_STATUS[lang]}</p>
    </div>
  </div>
  <div class="footer-bottom">© 2026 {SITE_NAME} · <a href="{up}{href_to('o-dannykh', lang)}#atribucion">© OpenStreetMap contributors</a> · INE Paraguay</div>
</footer>
''' + NAV_SCRIPT

NAV_SCRIPT = '''<script>
(function(){var b=document.querySelector('.nav-toggle'),n=document.getElementById('mainnav');
if(!b||!n)return;b.addEventListener('click',function(){var o=n.classList.toggle('open');b.setAttribute('aria-expanded',o);});})();
</script>'''

def breadcrumbs(pairs):
    parts = []
    for label, href in pairs:
        parts.append(f'<a href="{href}">{label}</a>' if href else f'<span aria-current="page">{label}</span>')
    return f'<nav class="breadcrumbs" aria-label="breadcrumbs">{" › ".join(parts)}</nav>'

def schema_breadcrumb(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": DOMAIN + u}
                                for i, (n, u) in enumerate(items)]}

PAGES_BUILT = []   # (page_id, lang) — для sitemap

def register(page_id, slugs):
    """Регистрирует динамическую страницу (территории и т.п.): slugs = {lang: путь от папки языка}."""
    SLUGS[page_id] = slugs

def page_url(page_id, lang):
    return f"{DOMAIN}/{lang}/{pretty(slug(page_id, lang))}"

def page(page_id, lang, title, description, body_html, extra_schema=None, body_class="", nav_active=None, quiet=False, head_extra="", with_footer=True):
    s = slug(page_id, lang)
    fname = f"{lang}/{s}"
    up = "../" * s.count("/")
    canonical = f"/{lang}/{pretty(s)}"
    url = lambda l: page_url(page_id, l)
    hreflang = "\n".join(f'<link rel="alternate" hreflang="{l}" href="{url(l)}">' for l in LANGS if slug(page_id, l))
    if slug(page_id, DEFAULT_LANG):
        hreflang += f'\n<link rel="alternate" hreflang="x-default" href="{url(DEFAULT_LANG)}">'
    schemas = extra_schema if isinstance(extra_schema, list) else ([extra_schema] if extra_schema else [])
    schema_tags = "\n".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in schemas)
    robots = "index,follow" if INDEXING else "noindex,follow"
    html = f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{DOMAIN}{canonical}">
{hreflang}
<link rel="icon" href="{up}../assets/img/favicon.svg" type="image/svg+xml">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:type" content="website">
<meta property="og:locale" content="{'ru_RU' if lang == 'ru' else 'es_PY'}">
<link rel="stylesheet" href="{up}../assets/css/style.css">
{head_extra.replace("{up}", up)}{schema_tags}
</head>
<body class="{body_class}">
{header(lang, nav_active or page_id, up, page_id)}
<main id="main">
{body_html}
</main>
{footer(lang, up) if with_footer else NAV_SCRIPT}
</body>
</html>'''
    out = os.path.join(ROOT, fname)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    PAGES_BUILT.append((page_id, lang))
    if not quiet:
        print("wrote", fname)
