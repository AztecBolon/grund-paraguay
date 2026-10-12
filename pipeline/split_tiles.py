#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Перенос тайлов карты частями (файл PMTiles больше лимита передачи в 30 МБ).
  python pipeline/split_tiles.py split   site/tiles/paraguay.pmtiles → site/tiles/parts/paraguay.pmtiles.partNN + sha256
  python pipeline/split_tiles.py join    обратная склейка с проверкой контрольной суммы
"""
import glob, hashlib, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, "site", "tiles", "paraguay.pmtiles")
PARTS = os.path.join(ROOT, "site", "tiles", "parts")
SIZE = 20 * 1024 * 1024   # передача на компьютер принимает файлы до ~25 МБ

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def split():
    os.makedirs(PARTS, exist_ok=True)
    for p in glob.glob(os.path.join(PARTS, "*")):
        os.remove(p)
    n = 0
    with open(FILE, "rb") as f:
        while True:
            b = f.read(SIZE)
            if not b:
                break
            n += 1
            with open(os.path.join(PARTS, f"paraguay.pmtiles.part{n:02d}"), "wb") as o:
                o.write(b)
    with open(os.path.join(PARTS, "paraguay.pmtiles.sha256"), "w") as o:
        o.write(sha(FILE) + "\n")
    print(f"{n} частей в {PARTS}")

def join():
    parts = sorted(glob.glob(os.path.join(PARTS, "paraguay.pmtiles.part*")))
    if not parts:
        sys.exit("нет частей в " + PARTS)
    want = open(os.path.join(PARTS, "paraguay.pmtiles.sha256")).read().strip()
    if os.path.exists(FILE) and sha(FILE) == want:
        print("тайлы уже склеены и совпадают с частями — пропускаю")
        return
    with open(FILE, "wb") as o:
        for p in parts:
            with open(p, "rb") as f:
                o.write(f.read())
    got = sha(FILE)
    print(f"склеено {len(parts)} частей → {FILE} ({os.path.getsize(FILE) / 1e6:.1f} МБ)")
    print("контрольная сумма: " + ("совпадает" if got == want else f"НЕ СОВПАДАЕТ ({got} ≠ {want})"))
    if got != want:
        sys.exit(1)

if __name__ == "__main__":
    {"split": split, "join": join}[sys.argv[1] if len(sys.argv) > 1 else "join"]()
