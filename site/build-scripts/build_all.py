#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сборка сайта одной командой:  python3 build_all.py
Порядок: стили → страницы → корень/sitemap/robots (sitemap перечисляет собранные страницы)."""
import os, build

here = os.path.dirname(os.path.abspath(__file__))

def build_css():
    with open(os.path.join(here, "style_base.css"), encoding="utf-8") as f:
        base = f.read()
    out = os.path.join(build.ROOT, "assets", "css", "style.css")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("/* Собирается build_all.py — правьте build-scripts/style_base.css */\n" + build.font_faces_css() + "\n" + base)
    print("wrote assets/css/style.css")

def build_favicon():
    out = os.path.join(build.ROOT, "assets", "img", "favicon.svg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#3B3FA6"/>'
           '<g transform="translate(4 4)" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
           '<path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/><path d="M8.6 10.2c1.1-.9 2.3-.9 3.4 0s2.3.9 3.4 0"/></g></svg>')
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg)
    print("wrote assets/img/favicon.svg")

def clean():
    """Сайт собирается с нуля: удаляем языковые папки и мини-карты, чтобы не оставались устаревшие страницы."""
    import shutil
    for d in build.LANGS + [os.path.join("assets", "maps")]:
        shutil.rmtree(os.path.join(build.ROOT, d), ignore_errors=True)

if __name__ == "__main__":
    clean()
    build_css()
    build_favicon()
    import pages_home, pages_o_dannykh, pages_territorios, pages_karta, pages_root
    pages_home.build()
    pages_o_dannykh.build()
    pages_territorios.build()
    pages_karta.build()
    pages_root.build()
    print(f"done: {len(build.PAGES_BUILT)} языковых страниц, indexing={'on' if build.INDEXING else 'off'}")
