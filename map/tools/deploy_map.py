#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Выкладка собранной карты на map.grandparaguay.com (GoDaddy cPanel) по FTPS.

    python tools/deploy_map.py            # упаковать, залить, распаковать, переключить
    python tools/deploy_map.py --dry-run  # только собрать архив и показать, что будет залито

Сначала соберите сайт: python site/build-scripts/build_all.py (и при необходимости
python pipeline/split_tiles.py join — чтобы был site/tiles/paraguay.pmtiles).

Доступы — в map/deploy.local.json (в git не попадает), образец — map/deploy.example.json.
Пароль FTP вводит владелец хостинга сам; скрипт его никуда, кроме FTP-сервера, не передаёт.

Как устроено (65 тыс. файлов по FTP по одному заливать часами):
 1. всё, кроме тайлов, пакуется в один zip;
 2. по FTPS заливаются zip, одноразовый распаковщик _deploy/extract.php (со случайным токеном)
    и — только если изменился — файл тайлов (под временным именем, затем переименование);
 3. распаковщик по HTTPS вызывается порциями: распаковать во временную папку, затем
    подменить каждую папку/файл верхнего уровня (старое → _deploy/old, новое → на место),
    удалить старое; в конце распаковщик и архив удаляются.
"""
import argparse, ftplib, hashlib, io, json, os, secrets, ssl, sys, time, urllib.parse, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
MAP = os.path.dirname(HERE)
SITE = os.path.join(MAP, "site")
WORK = os.path.join(MAP, ".deploy")
CONFIG = os.path.join(MAP, "deploy.local.json")
TILES_REL = "tiles/paraguay.pmtiles"
# Не выкладываются: генератор, служебные страницы, части тайлов, сами тайлы (идут отдельно).
EXCLUDE_TOP = {"build-scripts", "_dev", "tiles"}
EXCLUDE_FILES = {".DS_Store", "Thumbs.db"}
BATCH = 2500  # файлов за один вызов распаковщика (укладывается в лимит времени PHP)


def load_config():
    if not os.path.exists(CONFIG):
        sys.exit(f"Нет {CONFIG}. Скопируйте deploy.example.json в deploy.local.json и заполните.")
    with open(CONFIG, encoding="utf-8") as f:
        c = json.load(f)
    for k in ("ftp_host", "ftp_user", "ftp_password", "site_url"):
        if not c.get(k):
            sys.exit(f"В deploy.local.json не заполнено поле {k}")
    c.setdefault("tls_hostname", c["ftp_host"])
    c["site_url"] = c["site_url"].rstrip("/")
    return c


def build_zip():
    os.makedirs(WORK, exist_ok=True)
    path = os.path.join(WORK, "site.zip")
    tops, n, raw = set(), 0, 0
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for top in sorted(os.listdir(SITE)):
            if top in EXCLUDE_TOP:
                continue
            full = os.path.join(SITE, top)
            if os.path.isfile(full):
                if top in EXCLUDE_FILES:
                    continue
                z.write(full, top); tops.add(top); n += 1; raw += os.path.getsize(full)
                continue
            tops.add(top)
            for root, dirs, files in os.walk(full):
                dirs.sort()
                for fn in sorted(files):
                    if fn in EXCLUDE_FILES:
                        continue
                    fp = os.path.join(root, fn)
                    arc = os.path.relpath(fp, SITE).replace(os.sep, "/")
                    z.write(fp, arc); n += 1; raw += os.path.getsize(fp)
    for need in ("index.html", "ru", "es", "assets"):
        if need not in tops:
            sys.exit(f"В site/ нет {need} — сначала соберите сайт (build_all.py).")
    print(f"архив: {n} файлов, {raw/1e6:.0f} МБ → {os.path.getsize(path)/1e6:.0f} МБ ({path})")
    return path, sorted(tops)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


EXTRACT_PHP = r'''<?php
// Одноразовый распаковщик деплоя карты. Создаётся tools/deploy_map.py, удаляет себя сам.
declare(strict_types=1);
@set_time_limit(300);
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
const TOKEN = '__TOKEN__';
const TOPS = __TOPS__;
$root = dirname(__DIR__);
$dep  = __DIR__;
function out($a) { echo json_encode($a); exit; }
function rrm(string $p, int &$budget): bool {   // удаляет рекурсивно, не больше $budget файлов за вызов
    if (is_link($p) || is_file($p)) { if ($budget <= 0) return false; @unlink($p); $budget--; return true; }
    if (!is_dir($p)) return true;
    foreach (scandir($p) ?: [] as $f) {
        if ($f === '.' || $f === '..') continue;
        if (!rrm($p . '/' . $f, $budget)) return false;
    }
    return @rmdir($p) || !is_dir($p);
}
if (!hash_equals(TOKEN, (string)($_POST['token'] ?? ''))) { http_response_code(403); out(['ok' => false, 'error' => 'token']); }
$step = (string)($_POST['step'] ?? '');
$zipPath = $dep . '/site.zip';
if ($step === 'info') {
    $z = new ZipArchive();
    if ($z->open($zipPath) !== true) out(['ok' => false, 'error' => 'zip open']);
    out(['ok' => true, 'entries' => $z->numFiles, 'php' => PHP_VERSION]);
}
if ($step === 'extract') {
    $from = (int)$_POST['from']; $to = (int)$_POST['to'];
    $z = new ZipArchive();
    if ($z->open($zipPath) !== true) out(['ok' => false, 'error' => 'zip open']);
    $names = [];
    for ($i = $from; $i < min($to, $z->numFiles); $i++) { $names[] = $z->getNameIndex($i); }
    if (!$z->extractTo($dep . '/new', $names)) out(['ok' => false, 'error' => 'extract']);
    out(['ok' => true, 'done' => count($names)]);
}
if ($step === 'swap') {
    @mkdir($dep . '/old', 0755, true);
    $stamp = (string)time();
    foreach (TOPS as $t) {
        $new = $dep . '/new/' . $t; $cur = $root . '/' . $t;
        if (!file_exists($new)) continue;
        if (file_exists($cur)) { if (!@rename($cur, $dep . '/old/' . $t . '.' . $stamp)) out(['ok' => false, 'error' => 'move old ' . $t]); }
        if (!@rename($new, $cur)) out(['ok' => false, 'error' => 'move new ' . $t]);
    }
    out(['ok' => true]);
}
if ($step === 'cleanup') {   // вызывать, пока не вернёт left=false
    $budget = 4000;
    foreach (['old', 'new'] as $d) { if (!rrm($dep . '/' . $d, $budget)) out(['ok' => true, 'left' => true]); }
    @unlink($zipPath);
    out(['ok' => true, 'left' => false]);
}
if ($step === 'selfdestruct') { @unlink(__FILE__); out(['ok' => true]); }
out(['ok' => false, 'error' => 'step']);
'''


class FTPS(ftplib.FTP_TLS):
    """FTPS с проверкой сертификата по имени tls_hostname (у GoDaddy сертификат FTP выписан
    на *.prod.<дц>.secureserver.net, а не на домен сайта)."""
    def __init__(self, host, tls_hostname, **kw):
        super().__init__(context=ssl.create_default_context(), timeout=120, **kw)
        self._tls_host = tls_hostname
        self.connect(host, 21)
        self.host = tls_hostname  # используется как server_hostname при auth() и в каналах данных

    def ntransfercmd(self, cmd, rest=None):
        conn, size = ftplib.FTP.ntransfercmd(self, cmd, rest)
        if self._prot_p:
            conn = self.context.wrap_socket(conn, server_hostname=self._tls_host, session=self.sock.session)
        return conn, size


def ftp_connect(c):
    f = FTPS(c["ftp_host"], c["tls_hostname"])
    f.login(c["ftp_user"], c["ftp_password"])
    f.prot_p()
    f.set_pasv(True)
    return f


def ftp_mkdirs(f, path):
    cur = ""
    for part in [p for p in path.split("/") if p]:
        cur += "/" + part
        try:
            f.mkd(cur)
        except ftplib.error_perm:
            pass


def ftp_put(f, local, remote, label):
    size = os.path.getsize(local); sent = [0]; t0 = time.time(); last = [0.0]
    def cb(block):
        sent[0] += len(block)
        if time.time() - last[0] > 2:
            last[0] = time.time()
            print(f"\r  {label}: {sent[0]/1e6:.0f}/{size/1e6:.0f} МБ", end="", flush=True)
    with open(local, "rb") as fh:
        f.storbinary(f"STOR {remote}", fh, blocksize=1 << 16, callback=cb)
    print(f"\r  {label}: {size/1e6:.0f} МБ за {time.time()-t0:.0f} с" + " " * 20)


def ftp_read_text(f, remote):
    buf = io.BytesIO()
    try:
        f.retrbinary(f"RETR {remote}", buf.write)
    except ftplib.error_perm:
        return None
    return buf.getvalue().decode("utf-8", "replace").strip()


def call(c, token, **params):
    data = urllib.parse.urlencode({"token": token, **params}).encode()
    req = urllib.request.Request(c["site_url"] + "/_deploy/extract.php", data=data,
                                 headers={"User-Agent": "grandparaguay-map-deploy"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                res = json.loads(r.read().decode("utf-8"))
            if not res.get("ok"):
                sys.exit(f"распаковщик ответил ошибкой на шаге {params.get('step')}: {res}")
            return res
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt == 2:
                raise
            print(f"  повтор ({e})"); time.sleep(5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skip-tiles", action="store_true", help="не проверять и не заливать тайлы")
    ap.add_argument("--reuse-zip", action="store_true",
                    help="взять уже собранный .deploy/site.zip (если сайт с тех пор не пересобирался)")
    ap.add_argument("--upload-only", action="store_true", help="только залить по FTP, распаковку не запускать")
    ap.add_argument("--extract-only", action="store_true", help="только распаковать ранее залитое (--upload-only)")
    a = ap.parse_args()
    token_file = os.path.join(WORK, "extract.token")

    if a.extract_only:
        c = load_config()
        if not os.path.exists(token_file):
            sys.exit("нет .deploy/extract.token — сначала --upload-only")
        extract_remote(c, open(token_file).read().strip())
        os.remove(token_file)
        return

    if a.reuse_zip:
        zip_path = os.path.join(WORK, "site.zip")
        if not os.path.exists(zip_path):
            sys.exit("нет .deploy/site.zip — запустите без --reuse-zip")
        with zipfile.ZipFile(zip_path) as z:
            tops = sorted({n.split("/", 1)[0] for n in z.namelist()})
            print(f"архив: {len(z.namelist())} файлов (собран ранее)")
    else:
        zip_path, tops = build_zip()
    tiles = os.path.join(SITE, *TILES_REL.split("/"))
    tiles_sha = sha256(tiles) if os.path.exists(tiles) and not a.skip_tiles else None
    if not a.skip_tiles and not tiles_sha:
        sys.exit(f"Нет {TILES_REL} — склейте тайлы: python pipeline/split_tiles.py join")
    if a.dry_run:
        print("верхний уровень:", ", ".join(tops))
        print("тайлы sha256:", tiles_sha)
        return

    c = load_config()
    token = secrets.token_urlsafe(32)
    php = EXTRACT_PHP.replace("__TOKEN__", token).replace("__TOPS__", json.dumps(tops))  # JSON-массив = PHP-массив
    php_path = os.path.join(WORK, "extract.php")
    with open(php_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(php)

    print(f"FTP: {c['ftp_user']}@{c['ftp_host']}")
    f = ftp_connect(c)
    ftp_mkdirs(f, "/_deploy")
    ftp_put(f, zip_path, "/_deploy/site.zip", "site.zip")
    ftp_put(f, php_path, "/_deploy/extract.php", "extract.php")

    if tiles_sha:
        remote_sha = ftp_read_text(f, "/tiles/paraguay.pmtiles.sha256")
        if remote_sha == tiles_sha:
            print("  тайлы не изменились — пропускаю")
        else:
            ftp_mkdirs(f, "/tiles")
            ftp_put(f, tiles, "/tiles/paraguay.pmtiles.upload", "paraguay.pmtiles")
            try:
                f.delete("/tiles/paraguay.pmtiles")
            except ftplib.error_perm:
                pass
            f.rename("/tiles/paraguay.pmtiles.upload", "/tiles/paraguay.pmtiles")
            f.storbinary("STOR /tiles/paraguay.pmtiles.sha256", io.BytesIO(tiles_sha.encode()))
    f.quit()

    with open(token_file, "w") as fh:
        fh.write(token)
    if a.upload_only:
        print("залито; распаковка: python tools/deploy_map.py --extract-only")
        return
    extract_remote(c, token)
    os.remove(token_file)


def extract_remote(c, token):
    info = call(c, token, step="info")
    total = info["entries"]
    print(f"распаковка на сервере (PHP {info.get('php')}): {total} файлов")
    for i in range(0, total, BATCH):
        call(c, token, step="extract", **{"from": i, "to": i + BATCH})
        print(f"\r  {min(i + BATCH, total)}/{total}", end="", flush=True)
    print()
    call(c, token, step="swap")
    print("переключено на новую версию; удаляю старую…")
    while call(c, token, step="cleanup").get("left"):
        print(".", end="", flush=True)
    print()
    call(c, token, step="selfdestruct")
    print(f"готово: {c['site_url']}/")


if __name__ == "__main__":
    main()
