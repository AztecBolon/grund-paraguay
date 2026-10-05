#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Playwright-скриншоты ключевых страниц (десктоп 1280×900, мобильный 390×844).
python3 screenshots.py [папка_вывода]   (по умолчанию ../../docs/screenshots/etap-0)
Сайт отдаётся встроенным http.server — так относительные пути и шрифты работают как на хостинге."""
import os, sys, threading, functools, http.server, socketserver
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "..", "docs", "screenshots", "etap-2")
PAGES = [("ru-home", "ru/"), ("es-sobre-los-datos", "es/sobre-los-datos.html"),
         ("ru-territorios", "ru/territorios/"), ("es-territorios-s", "es/territorios/s/"),
         ("ru-itapua", "ru/itapua/"), ("ru-encarnacion", "ru/itapua/encarnacion/"),
         ("ru-encarnacion-barrio", "ru/itapua/encarnacion/la-catedral/"), ("es-asuncion", "es/asuncion/"),
         ("es-asuncion-barrio", "es/asuncion/las-mercedes/"), ("es-boqueron", "es/boqueron/")]
VIEWPORTS = [("desktop", 1280, 900, 1), ("mobile", 390, 844, 2)]

def main():
    os.makedirs(OUT, exist_ok=True)
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=ROOT)
    with socketserver.TCPServer(("127.0.0.1", 0), handler) as srv:
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        exe = "/opt/pw-browsers/chromium" if os.path.exists("/opt/pw-browsers/chromium") else None
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
            for vname, w, h, scale in VIEWPORTS:
                ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=scale)
                pg = ctx.new_page()
                for name, path in PAGES:
                    pg.goto(f"http://127.0.0.1:{port}/{path}", wait_until="networkidle")
                    pg.evaluate("document.fonts.ready")
                    overflow = pg.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                    f = os.path.join(OUT, f"{name}-{vname}.png")
                    pg.screenshot(path=f, full_page=True)
                    print(f"{f}  horizontal-overflow={overflow}")
                if vname == "mobile":
                    pg.goto(f"http://127.0.0.1:{port}/ru/", wait_until="networkidle")
                    pg.click(".nav-toggle")
                    pg.screenshot(path=os.path.join(OUT, "ru-home-mobile-menu.png"))
                ctx.close()
            b.close()
        srv.shutdown()

if __name__ == "__main__":
    main()
