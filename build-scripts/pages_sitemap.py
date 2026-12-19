#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Карта сайта — служебная страница со списком всех разделов и страниц со ссылками
(13.08.2026). Ссылка на неё — в дропдауне "Документы ▾" служебной строки (header-utility)
и в колонке "Документы" футера, см. FOOTER_LEGAL_ORDER в build.py.

Группы и заголовки берутся из NAV_LABELS/DOCS_LABEL, а не дублируются здесь строками —
если слаг или подпись пункта меню поменяются в build.py, карта сайта обновится сама при
пересборке, без риска разъехаться с реальной структурой."""
from build import page, breadcrumbs, schema_breadcrumb, NAV_LABELS, DOCS_LABEL, href_to, SERVICE_ORDER, alltag_href, hub_index_sorted
from pages_turizm import ATTRACTIONS, ATTR_TEXT, TURIZM_LABEL

# 19.12.2026 — карта сайта приведена к новой структуре: «Услуги» — три страницы услуг (включая
# «ВНЖ и седулу», которой раньше в карте не было) и блок «Сопровождение в повседневной жизни»;
# «Wichtig zu wissen» — тот же алфавитный указатель, что и на хабе (HUB_INDEX в build.py), плюс
# 20 страниц достопримечательностей под «Туризмом» (раньше их в карте не было).

SECTIONS = [
    dict(id="home"),
    dict(id="uslugi"),
    dict(id="kak-my-rabotaem", children=["protsess", "riski"]),
    dict(id="stoimost"),
    dict(id="paragvay-hub"),
    dict(id="o-kompanii"),
    dict(id="keisy"),
    dict(id="kontakty"),
    dict(id=None, children=["konfidentsialnost", "dokumenty", "terminologiya", "oferta", "politika", "sitemap"]),
]
DOCS_SUBCHILDREN = {"dokumenty": ["dok-temporal", "dok-permanente", "dok-investor", "dok-grazhdanstvo"]}


def li(href, label, sub=""):
    return f'<li><a href="{href}">{label}</a>{sub}</li>'


def children_html(sec_id, lang):
    """Список вложенных пунктов раздела карты сайта."""
    if sec_id == "uslugi":
        items = [li(href_to(pid, lang), NAV_LABELS[lang][pid]) for pid in SERVICE_ORDER]
        items.append(li(alltag_href(lang), NAV_LABELS[lang]["alltag"]))
        return "".join(items)
    if sec_id == "paragvay-hub":
        items = []
        for _letter, entries in hub_index_sorted(lang):
            for pid, title, _desc in entries:
                sub = ""
                if pid == "turizm":
                    sub = "<ul>" + "".join(
                        li(href_to("attr-" + a["id"], lang), ATTR_TEXT[a["id"]][lang]["title"]) for a in ATTRACTIONS
                    ) + "</ul>"
                items.append(li(href_to(pid, lang), title, sub))
        return "".join(items)
    out = []
    for cid in SECTION_CHILDREN.get(sec_id, []):
        sub_ids = DOCS_SUBCHILDREN.get(cid)
        sub = "<ul>" + "".join(li(href_to(s, lang), NAV_LABELS[lang][s]) for s in sub_ids) + "</ul>" if sub_ids else ""
        out.append(li(href_to(cid, lang), NAV_LABELS[lang][cid], sub))
    return "".join(out)


SECTION_CHILDREN = {sec["id"]: sec.get("children", []) for sec in SECTIONS}

SITEMAP = {
"ru": dict(
    title="Карта сайта — все страницы Grand Paraguay",
    description="Полный список разделов и страниц сайта Grand Paraguay со ссылками — быстрый способ найти нужный раздел.",
    h1="Карта сайта",
    lead="Полный список разделов и страниц сайта — если не получилось найти нужное через меню.",
),
"es": dict(
    title="Mapa del sitio — todas las páginas de Grand Paraguay",
    description="Lista completa de las secciones y páginas del sitio de Grand Paraguay con enlaces — una forma rápida de encontrar lo que busca.",
    h1="Mapa del sitio",
    lead="Lista completa de las secciones y páginas del sitio — por si no encontró lo que buscaba a través del menú.",
),
"en": dict(
    title="Sitemap — all Grand Paraguay pages",
    description="A complete list of Grand Paraguay's sections and pages with links — a quick way to find what you're looking for.",
    h1="Sitemap",
    lead="A complete list of the site's sections and pages — in case the menu didn't get you where you needed.",
),
"de": dict(
    title="Seitenübersicht — alle Seiten von Grand Paraguay",
    description="Vollständige Liste der Bereiche und Seiten von Grand Paraguay mit Links — ein schneller Weg, um das Gesuchte zu finden.",
    h1="Seitenübersicht",
    lead="Vollständige Liste der Bereiche und Seiten der Website — falls Sie über das Menü nicht gefunden haben, was Sie suchten.",
),
}

for lang, t in SITEMAP.items():
    groups_html = []
    for sec in SECTIONS:
        if sec["id"]:
            heading = f'<h2><a href="{href_to(sec["id"], lang)}">{NAV_LABELS[lang][sec["id"]]}</a></h2>'
        else:
            heading = f'<h2>{DOCS_LABEL[lang]}</h2>'
        inner = children_html(sec["id"], lang)
        children = f"<ul>{inner}</ul>" if inner else ""
        groups_html.append(f'<div class="prose sitemap-group" style="padding:0;max-width:100%;">{heading}{children}</div>')
    sitemap_body = f'''
{breadcrumbs([(NAV_LABELS[lang]["home"], href_to("home", lang)), (t["h1"], None)])}
<section class="hero" style="padding-top:24px;">
  <div class="wrap">
    <h1>{t["h1"]}</h1>
    <p class="lead">{t["lead"]}</p>
  </div>
</section>
<section style="padding-top:0;">
  <div class="wrap">
    <div class="grid grid-3 sitemap-groups">
      {"".join(groups_html)}
    </div>
  </div>
</section>
'''
    page("sitemap", lang, t["title"], t["description"], sitemap_body,
         extra_schema=schema_breadcrumb([(NAV_LABELS[lang]["home"], f"/{lang}/"), (t["h1"], f"/{lang}/{href_to('sitemap', lang)}")]),
         robots="noindex,follow")
