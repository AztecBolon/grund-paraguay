#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверка внутренних ссылок и якорей по всему собранному сайту.
Перенесено из check_links.py Grand Paraguay; добавлено: ссылки на папку («ru/»)
разрешаются в index.html, url(...) в CSS проверяются на существование файлов."""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

html_files, css_files = [], []
for dirpath, dirnames, filenames in os.walk(ROOT):
    if "build-scripts" in dirpath:
        continue
    for fn in filenames:
        rel = os.path.relpath(os.path.join(dirpath, fn), ROOT)
        if fn.endswith(".html"):
            html_files.append(rel)
        elif fn.endswith(".css"):
            css_files.append(rel)

href_re = re.compile(r'(?:href|src)="([^"]+)"')
css_url_re = re.compile(r'url\(([^)]+)\)')
id_re = re.compile(r'id="([^"]+)"')
_ids = {}

def ids_of(rel):
    if rel not in _ids:
        p = os.path.join(ROOT, rel)
        _ids[rel] = set(id_re.findall(open(p, encoding="utf-8").read())) if os.path.exists(p) else set()
    return _ids[rel]

def resolve(base_dir, target):
    if target.startswith("/"):
        r = target.lstrip("/")
    else:
        r = os.path.normpath(os.path.join(base_dir, target))
    if target.endswith("/") or os.path.isdir(os.path.join(ROOT, r)):
        r = os.path.join(r, "index.html")
    return os.path.normpath(r)

errors, checked = [], 0
for fname in html_files:
    content = open(os.path.join(ROOT, fname), encoding="utf-8").read()
    base = os.path.dirname(fname)
    for url in href_re.findall(content):
        checked += 1
        if url.startswith(("http://", "https://", "mailto:", "tel:")):
            continue
        target, _, anchor = url.partition("#")
        target = target.partition("?")[0]   # параметры (?t=код для карты) на путь не влияют
        rel = fname if target == "" else resolve(base, target)
        if not os.path.exists(os.path.join(ROOT, rel)):
            errors.append(f"[{fname}] broken link -> {url}  (resolved: {rel})")
            continue
        if anchor and not anchor.startswith("map=") and anchor not in ids_of(rel):   # #map=z/lat/lon — положение карты, не якорь
            errors.append(f"[{fname}] broken anchor -> {url}  (#{anchor} not in {rel})")

for fname in css_files:
    content = open(os.path.join(ROOT, fname), encoding="utf-8").read()
    for url in css_url_re.findall(content):
        url = url.strip("'\"")
        if url.startswith(("data:", "http")):
            continue
        checked += 1
        rel = resolve(os.path.dirname(fname), url)
        if not os.path.exists(os.path.join(ROOT, rel)):
            errors.append(f"[{fname}] missing file -> {url}")

print(f"Checked {checked} href/src/url references across {len(html_files)} HTML and {len(css_files)} CSS files.")
if errors:
    print(f"\n{len(errors)} PROBLEM(S) FOUND:\n")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("No broken links or anchors found.")
