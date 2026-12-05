# Карта Парагвая — map.grandparaguay.com

Справочник территорий, улиц и объектов Парагвая с интерактивной картой. RU + ES.
План работ — `design/promt-vnedrenie-karta-paragvaya.md`, решения и отчёты этапов —
`design/vnedrenie-karta-etap-N.md` в проекте Cowork (копия решений этапа 0 — `docs/`).

## Структура

- `data/raw/` — выгрузки источников как есть: `data/raw/<источник>/<ГГГГ-ММ-ДД>/`. Большие файлы в git не хранятся.
- `data/build/` — нормализованные данные (единая схема, поля источника/лицензии/даты/зоны обязательны).
- `pipeline/` — скрипты выгрузки и нормализации (этап 1), тайлы и поисковые индексы карты (этап 3).
- `site/` — публикуемый сайт: `ru/`, `es/`, `assets/`, `index.html`, `sitemap.xml`, `robots.txt`.
  `site/build-scripts/` — генератор (по образцу build.py Grand Paraguay); на хостинг не выкладывается.
- `docs/` — решения, скриншоты проверок.

## Локальный запуск (Windows, одной командой)

`run-local.bat` в корне: склеивает тайлы из частей (если нужно), собирает сайт, открывает браузер на http://127.0.0.1:8080/ru/.
Маршруты Valhalla локально не запускаются: кнопка маршрута скрыта, пока в `site/assets/js/config.js` пустой адрес сервера.

## Сборка и проверка

```
cd site/build-scripts
python3 build_all.py        # стили + все страницы + sitemap/robots
python3 check_links.py      # битые ссылки, якоря, файлы шрифтов из CSS
python3 screenshots.py      # Playwright: десктоп 1280×900 и мобильный 390×844 → docs/screenshots/etap-0
python3 devserver.py        # локальный сервер с Range (нужен для PMTiles) → http://127.0.0.1:8080/ru/karta/
python3 test_karta.py [--valhalla http://127.0.0.1:8002]   # 30 поисковых запросов, маршруты, скриншоты карты
```

## Карта (этап 3)

- `site/tiles/paraguay.pmtiles` — векторные тайлы: `python3 pipeline/build_tiles.py` (нужны osmium-tool и
  tippecanoe ≥ 2.17; на Windows — WSL или Docker). Для передачи файл режется на части:
  `python pipeline/split_tiles.py split|join`.
- `site/search/*.json` — поисковые индексы по источникам: `python3 pipeline/build_search.py`.
- `site/assets/js/map-core.js` (стиль и слои), `karta.js` (страница карты), `terr-map.js` (виджет на страницах территорий),
  `config.js` — адрес сервера маршрутов Valhalla (пусто — маршруты скрыты).
- Тайлы, индексы и граф Valhalla в git не хранятся.

Тексты страниц — в `pages_*.py` (RU и ES рядом). Стили — `style_base.css` (в `assets/css/style.css`
собираются вместе с @font-face, руками не править).

## Важные флаги (`build.py`)

- `INDEXING = True` — страницы открыты для индексации (сайт пока не публикуется, временно не закрываем). `False` ставит всем `noindex,follow`.
- `SITE_NAME`, `WORD_A/WORD_B` — рабочее имя «Paraguay Map», решение по имени и знаку открыто.
- `DEFAULT_LANG = "es"` — x-default и язык по умолчанию корневого редиректа (на согласование).
- `NAV_ORDER` — пункт меню добавляется только после публикации раздела.

## Шрифты

Самохостинг (OFL, лицензии в `site/assets/fonts/`): Manrope (заголовки), Golos Text (текст).
В Golos Text нет гуаранийских ẽ ĩ ũ ỹ, в обоих шрифтах нет комбинирующей тильды (g̃) и пусо (ʼ) —
они берутся из подмножества Noto Sans «PY Guarani». Проверочная страница: `site/_dev/tipografika.html`.

## Данные и лицензии (кратко)

OSM (ODbL) хранится отдельным слоем; дедупликация — таблицей соответствий
`osm_id ↔ overture_id ↔ id госреестра`, без слияния записей; всё производное от OSM публикуется
открыто под ODbL. Госданные — Декрет 4064/2015, ст. 38 (источник + дата, без впечатления официальности).

## Раздел «Иммигрантам» и связь с Grand Paraguay (этап 6)

- Данные — `data/curation/inmigrantes.json` (вручную, у каждой записи источник и дата) и
  `data/curation/horarios-terminal-encarnacion.csv` (расписание автовокзала с сайта муниципалитета).
  Страницы — `site/build-scripts/pages_inmigrantes.py`. Нотариусы — рубрика `escribanias` городов.
- Рекламный блок: `AD_SLOTS` в `build.py` (выключен; предпросмотр мест — `site/_dev/reklama.html`).
- Сайт Grand: модуль `map_link.py` в его `build-scripts` генерируется `python3 tools/export_grund_map.py <build-scripts Grand>`.
  Блоки на сайте Grand включаются флагом `MAP_LIVE = True` в `map_link.py` после публикации карты.

## Здания Google Open Buildings и открытые данные (13–15.10.2026)

- Здания: выгрузка слоя INE `OPEN_BUILDINGS_PY_1` кусками по bbox (`data/raw/open-buildings/<дата>/`, manifest.json),
  затем `python3 pipeline/ob_buildings.py` (уверенность ≥ 0,70, без пересечений со зданиями OSM) и
  `python3 pipeline/build_tiles.py tiles` — слой `buildings_ob` отдельно от OSM.
- Открытые данные, производные от OSM (ODbL): `python3 tools/export_opendata.py` → `site/datos-abiertos/`;
  ссылка — на странице «О данных».

## Раздел «Транспорт» (21.10.2026)

- Свежая выгрузка OSM: `data/raw/osm/<дата>/` (manifest.json). Разбор без osmium-tool и geopandas — нужны только
  `pip install osmium pyshp shapely`, работает на Windows.
- `python pipeline/extract_transport.py` → `data/build/transport/osm_transport.json` (аэродромы, пограничный контроль,
  переправы, автовокзалы, ЖД-станции, линии паромов, населённые пункты).
- `python pipeline/prepare_site_transporte.py` → `site/build-scripts/data/transporte.json`: все 45 постов DNM из
  `data/curation/transporte.json` (вручную, дословно со страницы DNM; точки — таблица `points`), классы аэропортов,
  отбор автовокзалов и переправ, привязка к дистриктам INE. Правила — в docstring скрипта.
- Страницы — `site/build-scripts/pages_transporte.py` (`/ru/transport/`, `/es/transporte/`), блок «Транспорт» на
  страницах дистриктов и департаментов. Слой карты и поиск — `site/search/transporte.geojson` (пишется при сборке),
  слои `tr` / `tr-top` в `map-core.js`, группа «Транспорт» в поиске `karta.js`. Тайлы пересобирать не нужно.

## Публикация на map.grandparaguay.com (с 03.12.2026)

Хостинг — тот же GoDaddy cPanel, что и у grandparaguay.com; папка поддомена —
`/home/k70mg18guesm/public_html/map.grandparaguay.com`. Доступы — в `map/deploy.local.json`
(в git не попадает, образец — `deploy.example.json`): FTP-аккаунт `deploy-map@grandparaguay.com`
(только папка поддомена) и токен cPanel API (для сертификата).

```
python pipeline/split_tiles.py join        # если нет site/tiles/paraguay.pmtiles
python site/build-scripts/build_all.py     # сборка (~2 мин)
python tools/deploy_map.py --dry-run       # что изменилось по сравнению с сервером (ничего не меняет)
python tools/deploy_map.py                 # заливка только изменённых файлов, удаление лишних
python tools/ssl_map.py                    # сертификат Let's Encrypt: продлевать раз в ~60 дней (действует 90)
```

По умолчанию `deploy_map.py` сверяет md5 файлов локальной сборки и сервера и заливает только разницу
(распаковка прямо на место, без атомарной подмены). Полная выкладка с подменой — `--full`
(`--reuse-zip`, `--upload-only` / `--extract-only` — только с ним), но на хостинге лимит 250 000 inodes,
карта занимает ~130 тыс., и вторая копия рядом не помещается — `--full` сейчас падает на распаковке.
Тайлы перезаливаются, только если изменился их sha256.
Маршруты (Valhalla) на хостинге не работают — `config.js` пустой, кнопка маршрута скрыта.
