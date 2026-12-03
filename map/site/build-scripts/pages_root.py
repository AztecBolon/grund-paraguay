#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Корневой /index.html (языковой пикер), sitemap.xml, robots.txt и служебная страница
шрифтов /_dev/tipografika.html (noindex, вне sitemap и меню)."""
import os
from build import (ROOT, DOMAIN, SITE_NAME, WORD_A, WORD_B, LANGS, DEFAULT_LANG, INDEXING,
                   BUILD_DATE, slug, icon, PAGES_BUILT)

LABELS = {
    "ru": ("Русский", "Справочник и карта Парагвая"),
    "es": ("Español", "Guía y mapa del Paraguay"),
}

def _write(rel, text):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote", rel)

def build_root():
    cards = "\n".join(f'<a class="hub-card" href="{l}/" hreflang="{l}" lang="{l}"><span><h3>{LABELS[l][0]}</h3><p>{LABELS[l][1]}</p></span></a>' for l in LANGS)
    dests = ", ".join(f"'{l}': '{l}/'" for l in LANGS)
    robots = "index,follow" if INDEXING else "noindex,follow"
    _write("index.html", f'''<!doctype html>
<html lang="{DEFAULT_LANG}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{SITE_NAME}</title>
<meta name="robots" content="noindex,follow">
<link rel="canonical" href="{DOMAIN}/">
{"".join(f'<link rel="alternate" hreflang="{l}" href="{DOMAIN}/{l}/">' for l in LANGS)}
<link rel="icon" href="assets/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/css/style.css">
<style>body{{min-height:100vh;display:flex;align-items:center;justify-content:center}}.picker{{max-width:460px;width:100%;padding:32px 16px;text-align:center}}.picker .brand{{justify-content:center;margin-bottom:24px}}.picker .hub-card{{text-align:left;margin-bottom:12px}}</style>
<script>(function(){{var s={LANGS!r},d='{DEFAULT_LANG}',L=navigator.languages||[navigator.language||d],t=d;
for(var i=0;i<L.length;i++){{var c=(L[i]||'').slice(0,2).toLowerCase();if(s.indexOf(c)!==-1){{t=c;break;}}}}
var m={{{dests}}};if(!/[?&]stay/.test(location.search))location.replace(m[t]);}})();</script>
</head>
<body><div class="picker">
<div class="brand"><span class="mark">{icon("mark")}</span><span class="word">{WORD_A}<em>{WORD_B}</em></span></div>
{cards}
</div></body></html>''')

SITEMAP_CHUNK = 10000  # лимит протокола — 50 000 URL и 50 МБ на файл; с hreflang 10 000 ≈ 4–5 МБ

def build_sitemap():
    """sitemap.xml — индекс (sitemapindex), сами адреса — в sitemap-1.xml, sitemap-2.xml, …"""
    import glob
    from build import page_url as url
    entries = []
    for pid, lang in PAGES_BUILT:
        alts = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{url(pid, l)}"/>' for l in LANGS if slug(pid, l))
        entries.append(f"  <url>\n    <loc>{url(pid, lang)}</loc>\n    <lastmod>{BUILD_DATE}</lastmod>{alts}\n  </url>")
    for old in glob.glob(os.path.join(ROOT, "sitemap-*.xml")):
        os.remove(old)
    parts = [entries[i:i + SITEMAP_CHUNK] for i in range(0, len(entries), SITEMAP_CHUNK)]
    for n, chunk in enumerate(parts, 1):
        _write(f"sitemap-{n}.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
               + "\n".join(chunk) + "\n</urlset>\n")
    _write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
           '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
           + "\n".join(f"  <sitemap>\n    <loc>{DOMAIN}/sitemap-{n}.xml</loc>\n    <lastmod>{BUILD_DATE}</lastmod>\n  </sitemap>"
                       for n in range(1, len(parts) + 1))
           + "\n</sitemapindex>\n")
    _write("robots.txt", f"User-agent: *\nDisallow: /_dev/\n\nSitemap: {DOMAIN}/sitemap.xml\n")

SPECIMENS = [
    ("Испанский", "Asunción · Encarnación · Ñemby · Caaguazú · San Pedro del Ycuamandiyú · Concepción"),
    ("Гуарани в топонимах", "Ypacaraí · Itauguá · Tobatí · Ybycuí · Yaguarón · Caacupé · Mbaracayú"),
    ("Гуарани, носовые гласные", "Ñeʼẽ · Paraguái · ỹ Ỹ ẽ ĩ ũ · Kaʼaguy · g̃ (g + комб. тильда)"),
    ("Русский", "Энкарнасьон, Асунсьон, Сьюдад-дель-Эсте; ёлка, «кавычки» — тире"),
]

def build_dev():
    rows = "".join(f'<div class="specimen"><div class="h">{t}</div><div class="b">{t}</div><small>{n}</small></div>' for n, t in SPECIMENS)
    _write("_dev/tipografika.html", f'''<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Тест шрифтов — {SITE_NAME}</title><meta name="robots" content="noindex,nofollow">
<link rel="stylesheet" href="../assets/css/style.css"></head>
<body><div class="layout prose"><h1 class="page-h1">Тест шрифтов на топонимах</h1>
<p class="lead">Верхняя строка — Manrope 800 (заголовки), нижняя — Golos Text 400 (текст). Символы, которых нет в шрифтах (ẽ ĩ ũ ỹ в Golos Text, комбинирующая тильда и пусо ʼ в обоих), подставляются из подмножества Noto Sans «PY Guarani».</p>
{rows}</div></body></html>''')

def build():
    build_root(); build_sitemap(); build_dev()

if __name__ == "__main__":
    build()
