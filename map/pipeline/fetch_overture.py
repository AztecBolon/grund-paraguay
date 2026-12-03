#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Выгрузка Overture Maps — Places по Парагваю (запускается на компьютере заказчика:
облачная среда не имеет доступа к хранилищу Overture).

Установка один раз:   pip install duckdb
Запуск из папки map:  python pipeline/fetch_overture.py

Результат: data/raw/overture-places/<ГГГГ-ММ-ДД>/places_py.parquet + manifest.json
Объём — порядка десятков МБ, время — несколько минут (DuckDB читает из облака только
нужные части файлов по bbox).
"""
import datetime, hashlib, json, os, sys

try:
    import duckdb
except ImportError:
    sys.exit("Нужен пакет duckdb:  pip install duckdb")

# Релиз Overture: по умолчанию определяется автоматически (последний в хранилище),
# можно задать вручную переменной окружения OVERTURE_RELEASE.
RELEASE = os.environ.get("OVERTURE_RELEASE")
BBOX = dict(xmin=-62.65, xmax=-54.25, ymin=-27.61, ymax=-19.28)   # Парагвай с запасом

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
today = datetime.date.today().isoformat()
out_dir = os.path.join(root, "data", "raw", "overture-places", today)
os.makedirs(out_dir, exist_ok=True)
out = os.path.join(out_dir, "places_py.parquet")
con = duckdb.connect()
con.execute("INSTALL spatial; LOAD spatial; INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2';")
if not RELEASE:
    print("Определяю последний релиз Overture …")
    files = con.execute("SELECT file FROM glob('s3://overturemaps-us-west-2/release/*/theme=places/type=place/*')").fetchall()
    releases = sorted({f[0].split("/release/")[1].split("/")[0] for f in files})
    if not releases:
        sys.exit("Не удалось получить список релизов; задайте OVERTURE_RELEASE вручную.")
    RELEASE = releases[-1]
src = f"s3://overturemaps-us-west-2/release/{RELEASE}/theme=places/type=place/*"
print(f"Overture {RELEASE}: читаю {src} …")
try:
    con.execute(f"""
    COPY (
      SELECT *
      FROM read_parquet('{src}', filename=true, hive_partitioning=1)
      WHERE bbox.xmin BETWEEN {BBOX['xmin']} AND {BBOX['xmax']}
        AND bbox.ymin BETWEEN {BBOX['ymin']} AND {BBOX['ymax']}
    ) TO '{out.replace(os.sep, '/')}' (FORMAT PARQUET);
    """)
except Exception as e:
    sys.exit(f"Ошибка чтения релиза {RELEASE}: {e}\n"
             "Проверьте номер релиза на https://docs.overturemaps.org/release/latest/ и запустите так:\n"
             "  set OVERTURE_RELEASE=<номер>  (Windows)   затем снова python pipeline/fetch_overture.py")

n = con.execute(f"SELECT count(*) FROM read_parquet('{out.replace(os.sep, '/')}')").fetchone()[0]
sha = hashlib.sha256(open(out, "rb").read()).hexdigest()
manifest = {
    "source": "Overture Maps Foundation — Places", "release": RELEASE, "url": src,
    "license": "CDLA-Permissive-2.0", "fetched_at": today, "bbox": BBOX,
    "records": n, "files": {"places_py.parquet": sha},
}
json.dump(manifest, open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(f"Готово: {n} мест → {out}")
