#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Переносит выгрузки этапа 1 из папки «Загрузки» в data/raw/<источник>/<дата>/ (на компьютере заказчика).
Запуск из папки map:  python pipeline/collect_downloads.py [путь_к_загрузкам]
Ничего не удаляет: файлы перемещаются; уже перенесённые пропускаются."""
import glob, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dl = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.expanduser("~"), "Downloads")
moved = 0
for p in glob.glob(os.path.join(dl, "py-ine-*")) + glob.glob(os.path.join(dl, "Diccionario_de_Variables.xlsx")):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(p))
    date = m.group(1) if m else "2026-10-05"
    dst = os.path.join(ROOT, "data", "raw", "ine", date); os.makedirs(dst, exist_ok=True)
    if not os.path.exists(os.path.join(dst, os.path.basename(p))):
        shutil.move(p, dst); moved += 1
for p in glob.glob(os.path.join(dl, "paraguay-*.osm.pbf")):
    m = re.search(r"paraguay-(\d{2})(\d{2})(\d{2})", os.path.basename(p))
    date = f"20{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else "unknown"
    dst = os.path.join(ROOT, "data", "raw", "osm", "2026-10-05" if date == "2026-10-03" else date); os.makedirs(dst, exist_ok=True)
    if not os.path.exists(os.path.join(dst, os.path.basename(p))):
        shutil.move(p, dst); moved += 1
print(f"перенесено файлов: {moved}")
