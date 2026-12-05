#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Выкладка собранной карты на map.grandparaguay.com (GoDaddy cPanel) по FTPS.

    python tools/deploy_map.py            # залить только изменённое (по умолчанию)
    python tools/deploy_map.py --dry-run  # сверить с сервером и показать, что будет залито/удалено
    python tools/deploy_map.py --full     # полная выкладка с подменой (см. ниже про лимит inodes)

Сначала соберите сайт: python site/build-scripts/build_all.py (и при необходимости
python pipeline/split_tiles.py join — чтобы был site/tiles/paraguay.pmtiles).

Доступы — в map/deploy.local.json (в git не попадает), образец — map/deploy.example.json.
Пароль FTP вводит владелец хостинга сам; скрипт его никуда, кроме FTP-сервера, не передаёт.

Инкрементальная выкладка (по умолчанию):
 1. по FTPS заливается одноразовый распаковщик _deploy/extract.php (со случайным токеном);
 2. распаковщик по HTTPS отдаёт md5 файлов на сервере (по папкам второго уровня),
    скрипт сравнивает их с md5 локальной сборки;
 3. изменённые и новые файлы пакуются в _deploy/delta.zip и распаковываются прямо на место,
    файлы, которых больше нет в сборке, удаляются (только внутри выкладываемых папок
    верхнего уровня; tiles/, _deploy/, .well-known/ не трогаются), пустые папки — тоже;
 4. тайлы — только если изменился sha256; в конце распаковщик и архив удаляются.
Новых inodes нужно столько, сколько новых файлов, — поэтому укладывается в лимит хостинга.
Подмена не атомарная: пока идёт распаковка, часть страниц уже новая, часть ещё старая.

Полная выкладка (--full; 65 тыс. файлов по FTP по одному заливать часами):
 1. всё, кроме тайлов, пакуется в один zip;
 2. по FTPS заливаются zip, распаковщик и — только если изменился — файл тайлов;
 3. распаковщик вызывается порциями: распаковать во временную папку, затем подменить каждую
    папку/файл верхнего уровня (старое → _deploy/old, новое → на место), удалить старое.
ВНИМАНИЕ: на хостинге лимит 250 000 inodes, карта занимает ~130 тыс. (каждая страница — папка
и index.html), и вторая полная копия рядом не помещается: распаковка падает с 'error': 'extract'.
Пользоваться --full можно, только если inodes хватает (cPanel → Quota/get_quota_info).
"""
from concurrent.futures import ThreadPoolExecutor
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
// --- инкрементальная выкладка ---
function rel_ok(string $p): string {   // путь относительно корня сайта, только внутри TOPS
    $p = str_replace('\\', '/', $p);
    if ($p === '' || $p[0] === '/' || preg_match('#(^|/)\.\.?(/|$)#', $p)) out(['ok' => false, 'error' => 'path ' . $p]);
    if (!in_array(explode('/', $p, 2)[0], TOPS, true)) out(['ok' => false, 'error' => 'path top ' . $p]);
    return $p;
}
if ($step === 'ls') {   // содержимое папки: [[имя, 'd'|'f'], ...]
    $rel = rel_ok((string)($_POST['path'] ?? '')); $full = $root . '/' . $rel; $res = [];
    if (is_dir($full)) foreach (scandir($full) ?: [] as $f) {
        if ($f === '.' || $f === '..') continue;
        $res[] = [$f, is_dir($full . '/' . $f) ? 'd' : 'f'];
    }
    out(['ok' => true, 'is_dir' => is_dir($full), 'entries' => $res]);
}
if ($step === 'hash') {   // md5 всех файлов под путём (или одного файла)
    $rel = rel_ok((string)($_POST['path'] ?? '')); $full = $root . '/' . $rel; $h = [];
    if (is_file($full)) { $h[$rel] = md5_file($full); }
    elseif (is_dir($full)) {
        $it = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($full, FilesystemIterator::SKIP_DOTS));
        foreach ($it as $f) {
            if (!$f->isFile()) continue;
            $h[$rel . '/' . str_replace('\\', '/', substr($f->getPathname(), strlen($full) + 1))] = md5_file($f->getPathname());
        }
    }
    out(['ok' => true, 'files' => (object)$h]);
}
if ($step === 'apply') {   // распаковать часть delta.zip прямо на место
    $from = (int)$_POST['from']; $to = (int)$_POST['to'];
    $z = new ZipArchive();
    if ($z->open($dep . '/delta.zip') !== true) out(['ok' => false, 'error' => 'delta open']);
    $names = [];
    for ($i = $from; $i < min($to, $z->numFiles); $i++) { $names[] = rel_ok($z->getNameIndex($i)); }
    if ($names && !$z->extractTo($root, $names)) out(['ok' => false, 'error' => 'apply']);
    out(['ok' => true, 'done' => count($names)]);
}
if ($step === 'delete') {   // удалить файлы и опустевшие папки над ними (не выше верхнего уровня)
    $list = json_decode((string)($_POST['paths'] ?? '[]'), true);
    if (!is_array($list)) out(['ok' => false, 'error' => 'paths']);
    $n = 0;
    foreach ($list as $p) {
        $rel = rel_ok((string)$p);
        if (is_file($root . '/' . $rel) && @unlink($root . '/' . $rel)) $n++;
        for ($d = dirname($rel); strpos($d, '/') !== false; $d = dirname($d)) {
            if (!@rmdir($root . '/' . $d)) break;   // не пустая — дальше вверх не идём
        }
    }
    out(['ok' => true, 'deleted' => $n]);
}
if ($step === 'selfdestruct') { @unlink($dep . '/delta.zip'); @unlink(__FILE__); out(['ok' => true]); }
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


def local_files():
    """{путь относительно site/: абсолютный путь} — то же, что пакуется в полный архив."""
    res = {}
    for top in sorted(os.listdir(SITE)):
        if top in EXCLUDE_TOP or top in EXCLUDE_FILES:
            continue
        full = os.path.join(SITE, top)
        if os.path.isfile(full):
            res[top] = full
            continue
        for root, dirs, files in os.walk(full):
            for fn in files:
                if fn not in EXCLUDE_FILES:
                    fp = os.path.join(root, fn)
                    res[os.path.relpath(fp, SITE).replace(os.sep, "/")] = fp
    for need in ("index.html", "ru", "es", "assets"):
        if need not in res and not any(k.startswith(need + "/") for k in res):
            sys.exit(f"В site/ нет {need} — сначала соберите сайт (build_all.py).")
    return res


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def tops_of(files):
    return sorted({k.split("/", 1)[0] for k in files})


def upload_extractor(f, c, tops):
    token = secrets.token_urlsafe(32)
    php = EXTRACT_PHP.replace("__TOKEN__", token).replace("__TOPS__", json.dumps(tops))  # JSON-массив = PHP-массив
    php_path = os.path.join(WORK, "extract.php")
    with open(php_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(php)
    ftp_mkdirs(f, "/_deploy")
    ftp_put(f, php_path, "/_deploy/extract.php", "extract.php")
    return token


def upload_tiles(f, skip):
    tiles = os.path.join(SITE, *TILES_REL.split("/"))
    if skip:
        return
    if not os.path.exists(tiles):
        sys.exit(f"Нет {TILES_REL} — склейте тайлы: python pipeline/split_tiles.py join (или --skip-tiles)")
    tiles_sha = sha256(tiles)
    if ftp_read_text(f, "/tiles/paraguay.pmtiles.sha256") == tiles_sha:
        print("  тайлы не изменились — пропускаю")
        return
    ftp_mkdirs(f, "/tiles")
    ftp_put(f, tiles, "/tiles/paraguay.pmtiles.upload", "paraguay.pmtiles")
    try:
        f.delete("/tiles/paraguay.pmtiles")
    except ftplib.error_perm:
        pass
    f.rename("/tiles/paraguay.pmtiles.upload", "/tiles/paraguay.pmtiles")
    f.storbinary("STOR /tiles/paraguay.pmtiles.sha256", io.BytesIO(tiles_sha.encode()))


def remote_hashes(c, token, tops):
    """md5 файлов на сервере: по одному запросу на каждую папку/файл второго уровня."""
    res, t0 = {}, time.time()
    for top in tops:
        ls = call(c, token, step="ls", path=top)
        if not ls["is_dir"]:
            res.update(call(c, token, step="hash", path=top)["files"])
            continue
        for name, _kind in ls["entries"]:
            res.update(call(c, token, step="hash", path=f"{top}/{name}")["files"])
            print(f"\r  md5 на сервере: {len(res)} файлов", end="", flush=True)
    print(f"\r  md5 на сервере: {len(res)} файлов за {time.time()-t0:.0f} с" + " " * 10)
    return res


def deploy_delta(a):
    files = local_files()
    tops = tops_of(files)
    t0 = time.time()
    with ThreadPoolExecutor(16) as ex:   # на Windows узкое место — открытие файлов, не md5
        local = dict(zip(files, ex.map(md5, files.values())))
    print(f"локально: {len(local)} файлов, md5 за {time.time()-t0:.0f} с")

    c = load_config()
    os.makedirs(WORK, exist_ok=True)
    print(f"FTP: {c['ftp_user']}@{c['ftp_host']}")
    f = ftp_connect(c)
    token = upload_extractor(f, c, tops)
    f.quit()
    try:
        remote = remote_hashes(c, token, tops)
        changed = sorted(k for k, h in local.items() if remote.get(k) != h)
        new = sum(1 for k in changed if k not in remote)
        gone = sorted(k for k in remote if k not in local)
        print(f"изменилось: {len(changed)} (из них новых {new}), удалить: {len(gone)}")
        for k in changed[:15]:
            print("  ~", k)
        for k in gone[:15]:
            print("  -", k)
        if a.dry_run:
            return

        f = ftp_connect(c)
        if changed:
            zip_path = os.path.join(WORK, "delta.zip")
            with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
                for k in changed:
                    z.write(files[k], k)
            ftp_put(f, zip_path, "/_deploy/delta.zip", "delta.zip")
        upload_tiles(f, a.skip_tiles)
        f.quit()

        for i in range(0, len(changed), BATCH):
            call(c, token, step="apply", **{"from": i, "to": i + BATCH})
            print(f"\r  распаковано {min(i + BATCH, len(changed))}/{len(changed)}", end="", flush=True)
        if changed:
            print()
        for i in range(0, len(gone), 1000):
            call(c, token, step="delete", paths=json.dumps(gone[i:i + 1000]))
            print(f"\r  удалено {min(i + 1000, len(gone))}/{len(gone)}", end="", flush=True)
        if gone:
            print()
        print(f"готово: {c['site_url']}/")
    finally:
        call(c, token, step="selfdestruct")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true",
                    help="без --full: сверить с сервером и показать разницу, ничего не меняя; "
                         "с --full: только собрать архив")
    ap.add_argument("--full", action="store_true",
                    help="полная выкладка с подменой папок (нужно ~130 тыс. свободных inodes)")
    ap.add_argument("--skip-tiles", action="store_true", help="не проверять и не заливать тайлы")
    ap.add_argument("--reuse-zip", action="store_true",
                    help="--full: взять уже собранный .deploy/site.zip (если сайт с тех пор не пересобирался)")
    ap.add_argument("--upload-only", action="store_true", help="--full: только залить по FTP, распаковку не запускать")
    ap.add_argument("--extract-only", action="store_true", help="--full: только распаковать ранее залитое (--upload-only)")
    a = ap.parse_args()
    if not a.full:
        if a.reuse_zip or a.upload_only or a.extract_only:
            sys.exit("--reuse-zip / --upload-only / --extract-only — только вместе с --full")
        deploy_delta(a)
        return
    deploy_full(a)


def deploy_full(a):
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
    if not a.skip_tiles and not os.path.exists(os.path.join(SITE, *TILES_REL.split("/"))):
        sys.exit(f"Нет {TILES_REL} — склейте тайлы: python pipeline/split_tiles.py join")
    if a.dry_run:
        print("верхний уровень:", ", ".join(tops))
        return

    c = load_config()
    print(f"FTP: {c['ftp_user']}@{c['ftp_host']}")
    f = ftp_connect(c)
    ftp_mkdirs(f, "/_deploy")
    ftp_put(f, zip_path, "/_deploy/site.zip", "site.zip")
    token = upload_extractor(f, c, tops)
    upload_tiles(f, a.skip_tiles)
    f.quit()

    with open(token_file, "w") as fh:
        fh.write(token)
    if a.upload_only:
        print("залито; распаковка: python tools/deploy_map.py --full --extract-only")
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
    # консоль Windows в cp1251 не печатает «→» и падает посреди выкладки
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8", errors="replace")
    main()
