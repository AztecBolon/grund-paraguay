#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Пайплайн одной командой:  python3 pipeline/run_all.py
raw → манифесты → OSM → INE → Overture (если есть) → замеры → данные для страниц территорий → поисковые индексы карты.
Тайлы карты — отдельно: python3 pipeline/build_tiles.py (нужны osmium-tool и tippecanoe; на Windows — WSL/Docker).
Сайт после этого: python3 site/build-scripts/build_all.py (только стандартная библиотека Python)."""
import subprocess, sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__))
for step in ["register_raw.py", "extract_osm.py", "normalize_ine.py", "normalize_overture.py", "measure.py", "prepare_site_territorios.py", "extract_bus_lines.py", "prepare_site_ciudad.py all", "build_search.py"]:
    t = time.time(); print(f"== {step}")
    r = subprocess.run([sys.executable, os.path.join(HERE, step.split()[0])] + step.split()[1:])
    if r.returncode:
        sys.exit(f"шаг {step} завершился с ошибкой")
    print(f"   {time.time() - t:.0f} с")
