#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверка карты (этап 3): 30 поисковых запросов, маршруты, скриншоты.
python3 test_karta.py [папка_скриншотов] [--valhalla http://127.0.0.1:8002]

Запрос засчитан, если среди первых 5 результатов есть ожидаемый (название + при необходимости подпись).
Маршруты проверяются, только если указан --valhalla (локальный valhalla_service)."""
import os, sys, json, unicodedata, time
from playwright.sync_api import sync_playwright
import devserver

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = [a for a in sys.argv[1:]]
VALHALLA = None
if "--valhalla" in args:
    i = args.index("--valhalla"); VALHALLA = args[i + 1]; del args[i:i + 2]
OUT = args[0] if args else os.path.join(ROOT, "..", "docs", "screenshots", "etap-3")

def n(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")

# (запрос, что должно быть в названии, что должно быть в подписи или None, тип)
Q = [
    ("Encarnación", "encarnacion", "distrito", "территория"),
    ("encarnacion", "encarnacion", "distrito", "территория без диакритики"),
    ("Энкарнасьон", "encarnacion", None, "территория по-русски"),
    ("Asunción", "asuncion", "capital", "территория"),
    ("Ciudad del Este", "ciudad del este", "distrito", "территория"),
    ("Сьюдад-дель-Эсте", "ciudad del este", None, "территория по-русски"),
    ("Итапуа", "itapua", "departamento", "департамент по-русски"),
    ("San Lorenzo, Central", "san lorenzo", "distrito", "территория с уточнением"),
    ("La Catedral, Encarnación", "la catedral", "encarnacion", "барио с уточнением"),
    ("Las Mercedes, Asunción", "las mercedes", "asuncion", "барио"),
    ("Villa Morra", "villa morra", None, "барио"),
    ("Hohenau", "hohenau", "distrito", "территория"),
    ("Cambyretá", "cambyreta", "distrito", "территория"),
    ("Mcal. Estigarribia, Encarnación", "estigarribia", "encarnacion", "улица, сокращение"),
    ("Mariscal Estigarribia", "estigarribia", None, "улица"),
    ("Avda. Mariscal López, Asunción", "mariscal lopez", "asuncion", "улица"),
    ("Costanera, Encarnación", "costanera", "encarnacion", "улица"),
    ("Carlos Antonio López, Encarnación", "carlos antonio lopez", "encarnacion", "улица"),
    ("Mcal Estigarribia y 25 de Mayo, Encarnación", "25 de mayo", "encarnacion", "перекрёсток"),
    ("25 de Mayo y Estigarribia, Encarnación", "estigarribia", "encarnacion", "перекрёсток, обратный порядок"),
    ("Curupayty esq. Estigarribia, Encarnación", "curupayty", "encarnacion", "перекрёсток через esq."),
    ("España y Brasil, Asunción", "brasil", "asuncion", "перекрёсток"),
    ("Universidad Nacional de Itapúa", "universidad nacional de itapua", None, "объект"),
    ("Superseis", "superseis", None, "объект"),
    ("Terminal de Ómnibus, Encarnación", "terminal", None, "объект с уточнением"),
    ("Hospital Regional, Encarnación", "hospital regional", None, "объект"),
    ("Banco Nacional de Fomento, Encarnación", "banco nacional de fomento", None, "объект"),
    ("farmacia, Encarnación", "farmacia", None, "объект по слову"),
    ("Shopping del Sol", "shopping del sol", None, "объект"),
    ("Aeropuerto Silvio Pettirossi", "aeropuerto", None, "объект"),
]

ROUTES = [  # (название, откуда lon,lat, куда lon,lat, режим, допустимая длина км)
    ("Энкарнасьон: центр → Costanera", (-55.8665, -27.3365), (-55.8800, -27.3300), "auto", (1, 5)),
    ("Энкарнасьон: центр → Costanera пешком", (-55.8665, -27.3365), (-55.8800, -27.3300), "pedestrian", (1, 4)),
    ("Асунсьон: центр → Villa Morra", (-57.6370, -25.2830), (-57.5740, -25.2950), "auto", (6, 15)),
    ("Асунсьон: центр → Villa Morra пешком", (-57.6370, -25.2830), (-57.5740, -25.2950), "pedestrian", (6, 12)),
    ("Энкарнасьон → Асунсьон", (-55.8665, -27.3365), (-57.6370, -25.2830), "auto", (330, 420)),
    ("Сьюдад-дель-Эсте → Энкарнасьон", (-54.6110, -25.5100), (-55.8665, -27.3365), "auto", (250, 330)),
]

def main():
    os.makedirs(OUT, exist_ok=True)
    srv, port = devserver.serve(ROOT)
    base = f"http://127.0.0.1:{port}"
    exe = "/opt/pw-browsers/chromium" if os.path.exists("/opt/pw-browsers/chromium") else None
    report = {"queries": [], "routes": []}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=exe, args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"]) if exe else p.chromium.launch()
        ctx = b.new_context(viewport={"width": 1280, "height": 860})
        if VALHALLA:
            ctx.add_init_script(f"window.PYMAP_CONFIG={{valhalla:{json.dumps(VALHALLA)}}};")
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(base + "/es/mapa/", wait_until="networkidle")
        pg.wait_for_function("window.PYMapApp && PYMapApp.map.loaded()", timeout=60000)
        ok = 0
        for q, want, sub, kind in Q:
            t0 = time.time()
            rows = pg.evaluate("""q => PYMapApp.search(q).then(() =>
                [...document.querySelectorAll('#mp-body .mp-row')].map(r => [r.querySelector('b').innerText, r.querySelector('small').innerText]))""", q)
            ms = int((time.time() - t0) * 1000)
            top = rows[:5]
            hit = next((i for i, (ti, su) in enumerate(top) if n(want) in n(ti) and (sub is None or n(sub) in n(su))), None)
            ok += hit is not None
            report["queries"].append({"q": q, "kind": kind, "ok": hit is not None, "pos": None if hit is None else hit + 1,
                                      "ms": ms, "top": [f"{a} — {s}" for a, s in top[:3]]})
            print(("OK  " if hit is not None else "FAIL"), q, "→", top[:2], f"{ms} ms")
        report["pass"] = f"{ok}/{len(Q)}"
        print("search:", report["pass"])

        # скриншоты: десктоп
        pg.evaluate("PYMapApp.search('Encarnación')")
        pg.wait_for_timeout(500)
        pg.click("#mp-body .mp-row")
        pg.wait_for_timeout(3500)
        pg.screenshot(path=os.path.join(OUT, "es-mapa-encarnacion-desktop.png"))
        pg.goto(base + "/ru/karta/#map=15.5/-27.3355/-55.8680", wait_until="networkidle")
        pg.wait_for_function("window.PYMapApp && PYMapApp.map.loaded()", timeout=60000)
        pg.click("#mp-chips [data-rb=farmacias]")
        pg.wait_for_timeout(3500)
        pg.screenshot(path=os.path.join(OUT, "ru-karta-farmacias-encarnacion-desktop.png"))
        pg.click("#mp-chips [data-rb='']")
        pg.evaluate("PYMapApp.search('Mcal Estigarribia y 25 de Mayo, Encarnación')")
        pg.wait_for_timeout(800)
        pg.click("#mp-body .mp-row")
        pg.wait_for_timeout(3500)
        pg.screenshot(path=os.path.join(OUT, "ru-karta-cruce-desktop.png"))
        pg.goto(base + "/ru/itapua/encarnacion/", wait_until="networkidle")
        pg.click(".tm-open")
        pg.wait_for_timeout(5000)
        pg.locator(".mapcard").screenshot(path=os.path.join(OUT, "ru-encarnacion-widget-desktop.png"))

        if VALHALLA:
            pg.goto(base + "/ru/karta/", wait_until="networkidle")
            pg.wait_for_function("window.PYMapApp && PYMapApp.map.loaded()", timeout=60000)
            for name, a, c, mode, (lo, hi) in ROUTES:
                pg.evaluate("""([a, c, mode]) => { var s = PYMapApp.state; s.mode = mode; s.from = s.to = null;
                    PYMapApp.setPoint('from', {lon: a[0], lat: a[1], label: 'A'}); PYMapApp.setPoint('to', {lon: c[0], lat: c[1], label: 'B'}); }""", [a, c, mode])
                pg.wait_for_function("!PYMapApp.state.busy", timeout=30000)
                st = pg.evaluate("({r: PYMapApp.state.result && {km: PYMapApp.state.result.km, time: PYMapApp.state.result.time, steps: PYMapApp.state.result.steps.length, first: PYMapApp.state.result.steps[0].t}, err: PYMapApp.state.err})")
                st["ok"] = bool(st["r"] and lo <= st["r"]["km"] <= hi)
                report["routes"].append({"name": name, "mode": mode, "expect_km": [lo, hi], **st})
                print("route", name, st)
            pg.wait_for_timeout(2500)
            pg.screenshot(path=os.path.join(OUT, "ru-karta-route-desktop.png"))
            pg.evaluate("""() => { var s = PYMapApp.state; s.mode = 'auto'; s.from = s.to = null;
                PYMapApp.setPoint('from', {lon: -55.8665, lat: -27.3365, label: 'Centro'}); PYMapApp.setPoint('to', {lon: -55.8800, lat: -27.3300, label: 'Costanera'}); }""")
            pg.wait_for_function("!PYMapApp.state.busy", timeout=30000)
            pg.wait_for_timeout(6000)
            pg.screenshot(path=os.path.join(OUT, "ru-karta-route-encarnacion-desktop.png"))
        report["page_errors"] = errors
        ctx.close()

        # мобильный
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.goto(base + "/ru/karta/", wait_until="networkidle")
        pg.wait_for_function("window.PYMapApp && PYMapApp.map.loaded()", timeout=60000)
        pg.wait_for_timeout(1500)
        pg.screenshot(path=os.path.join(OUT, "ru-karta-mobile.png"))
        pg.fill("#mp-q", "Энкарнасьон")
        pg.wait_for_timeout(2500)
        pg.screenshot(path=os.path.join(OUT, "ru-karta-search-mobile.png"))
        pg.click("#mp-body .mp-row")
        pg.wait_for_timeout(3500)
        pg.screenshot(path=os.path.join(OUT, "ru-karta-encarnacion-mobile.png"))
        report["mobile_overflow"] = pg.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        pg.goto(base + "/es/itapua/encarnacion/", wait_until="networkidle")
        pg.click(".tm-open")
        pg.wait_for_timeout(5000)
        pg.locator(".mapcard").screenshot(path=os.path.join(OUT, "es-encarnacion-widget-mobile.png"))
        ctx.close()
        b.close()
    srv.shutdown()
    with open(os.path.join(OUT, "test_karta.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("page errors:", report["page_errors"])

if __name__ == "__main__":
    main()
