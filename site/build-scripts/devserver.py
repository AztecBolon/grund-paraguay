#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Локальный сервер для проверки карты: как http.server, но с поддержкой Range (нужно для PMTiles).
python3 devserver.py [папка_сайта] [порт]  → http://127.0.0.1:8080/es/mapa/"""
import functools, os, re, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def send_head(self):
        rng = self.headers.get("Range")
        path = self.translate_path(self.path)
        if not rng or not os.path.isfile(path):
            return super().send_head()
        m = re.match(r"bytes=(\d+)-(\d*)", rng); size = os.path.getsize(path)
        a = int(m.group(1)); b = int(m.group(2)) if m.group(2) else size - 1
        b = min(b, size - 1)
        f = open(path, "rb"); f.seek(a)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
        self.send_header("Content-Length", str(b - a + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        self._left = b - a + 1
        return f
    def copyfile(self, src, dst):
        n = getattr(self, "_left", None)
        if n is None: return super().copyfile(src, dst)
        while n > 0:
            buf = src.read(min(65536, n))
            if not buf: break
            dst.write(buf); n -= len(buf)
        self._left = None
def serve(root, port=0):
    """Запуск в фоне (для тестов): возвращает (сервер, порт)."""
    import functools, threading
    srv = ThreadingHTTPServer(("127.0.0.1", port), functools.partial(H, directory=root))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]

if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8080
    print(f"http://127.0.0.1:{port}/es/mapa/  (Ctrl+C — стоп)")
    ThreadingHTTPServer(("127.0.0.1", port), functools.partial(H, directory=root)).serve_forever()
