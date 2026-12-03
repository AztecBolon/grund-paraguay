# Единая схема данных (этап 1)

Все слои — GeoParquet, EPSG:4326, в `data/build/<источник>/`. Источники не смешиваются в одну таблицу (ODbL, решение этапа 0 п.5): связь между ними — таблица соответствий (этап 2).

**Обязательные поля каждой записи:** `source` (источник и слой), `license`, `source_date` (дата обновления у источника), `fetched_at` (дата выгрузки), `zone` (A–F; для OSM — по барио INE, в который попадает точка; `outside` — вне Парагвая).

## Территории — `ine/territorios.parquet`
| поле | что |
|---|---|
| `level` | `departamento` / `distrito` / `barrio_localidad` |
| `code` | код INE: департамент `07`, дистрикт `0701`, барио `07011001` (дпт+дист+зона+барио) |
| `parent_code` | код родителя |
| `name` | название (исправлена двойная кодировка части записей INE) |
| `urban` | городская (`AREA=1`) или сельская зона — для барио |
| `population_2022` | население по переписи 2022 (барио — `barloc_absoluto`, дистрикт — `distritos_con_indicadores`) |
| `zone` | A–F (дистрикт/барио) |

## Улицы
- `ine/ine_vias.parquet` — `name`, `type` (Calle Urbana, Camino Rural…), `surface`, `length_m`, `urban`, `zone`; линии.
- `osm/osm_highways.parquet` — `highway`, `name`, `ref`, `surface`, `length_m`, центроид.

## Объекты (с рубрикой)
- `ine/ine_poi.parquet` — `rubric` (`educacion`, `salud_publica`, `policia`, `municipalidad`, `gobernacion`, `plaza_parque`), `name`, `type`, `sector` (публичный/частный), `category`, `barloc_code`, `urban`, `zone`.
- `osm/osm_poi.parquet` — `key`/`value` (amenity=school…), `name`, адресные и контактные теги.
- `overture/overture_places.parquet` — `overture_id`, `name`, `category`, `confidence` (после выгрузки на компьютере заказчика).
- `ine/ine_unidades.parquet` — экономические единицы переписи: только `category`/`type`, без названий → для счётчиков «рядом», не для страниц.

Рубрики для замеров (`pipeline/measure.py`, `RUBRICS_OSM`): escuelas, salud, farmacias, bancos, cajeros, supermercados, gastronomia, policia, gobierno, paradas_bus.

## Здания
Не загружались на этапе 1: в OSM ~1,7 млн, у INE перепубликован Google Open Buildings (4,67 млн). Нужны только для зон B и A — загрузка по bbox на этапе 4.

## Прочее
- `osm/osm_addr.parquet` — все объекты с `addr:*` (замеры номеров и индексов).
- `osm/osm_bus_routes.parquet` — автобусные relations (центроид по членам-путям).
- `measure/measure.json`, `measure/objects_by_rubric_zone.csv` — отчёт замеров.

## Правила дедупликации (предложение по замерам)
Для одной рубрики, между источниками:
1. **Автоматически одно и то же**: расстояние ≤ 150 м **и** сходство нормализованных названий (token set) ≥ 80.
2. **На ручную проверку**: расстояние ≤ 50 м и сходство 60–79, либо у одной из записей нет названия.
3. Иначе — разные объекты.
Нормализация названия: нижний регистр, без диакритики, без служебных слов («escuela», «colegio», «puesto de salud», «comisaría», «N.º»…).
Порог `confidence` для Overture (по калибровке, этап 1): 0,5 — аптеки, банки, медицина, школы; 0,7 — магазины и общепит. Проверяется ручной выборкой на этапе 4.
