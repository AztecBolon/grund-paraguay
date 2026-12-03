#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Бесплатный сертификат Let's Encrypt для map.grandparaguay.com и установка его в cPanel.

    python tools/ssl_map.py              # получить/продлить и установить
    python tools/ssl_map.py --staging    # пробный прогон на тестовом сервере Let's Encrypt (сертификат не доверенный)
    python tools/ssl_map.py --no-install # только получить, файлы — в map/.deploy/ssl/

Зачем: на тарифе GoDaddy Economy AutoSSL выключен, а сертификат основного домена поддомен
не покрывает. Сертификат действует 90 дней — продлевать этой же командой раз в ~60 дней.

Нужно в map/deploy.local.json (в git не попадает):
  ftp_* — те же, что для deploy_map.py (проверочный файл кладётся в /.well-known/acme-challenge/);
  cpanel_host, cpanel_user, cpanel_api_token — для установки сертификата (cPanel → «Manage API Tokens»).

Подпись запросов к Let's Encrypt — через openssl из командной строки (по образцу acme-tiny),
без сторонних Python-пакетов. Ключи лежат в map/.deploy/ssl/ и в git не попадают.
"""
import argparse, base64, binascii, hashlib, io, json, os, re, subprocess, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deploy_map  # noqa: E402  (FTP-подключение и конфиг)

DOMAINS = ["map.grandparaguay.com"]
SSL_DIR = os.path.join(deploy_map.WORK, "ssl")
DIRECTORY = {
    "prod": "https://acme-v02.api.letsencrypt.org/directory",
    "staging": "https://acme-staging-v02.api.letsencrypt.org/directory",
}
UA = {"User-Agent": "grandparaguay-map-ssl"}


def b64(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def openssl(args, data=None):
    p = subprocess.run(["openssl"] + args, input=data, capture_output=True)
    if p.returncode != 0:
        sys.exit("openssl " + " ".join(args) + "\n" + p.stderr.decode(errors="replace"))
    return p.stdout


class Acme:
    def __init__(self, account_key, directory_url):
        self.key = account_key
        out = openssl(["rsa", "-in", account_key, "-noout", "-text"]).decode()
        mod, exp = re.search(r"modulus:\s+00:([a-f0-9:\s]+?)\npublicExponent: ([0-9]+)", out, re.S).groups()
        exp = "{0:x}".format(int(exp)); exp = "0" + exp if len(exp) % 2 else exp
        self.jwk = {"e": b64(binascii.unhexlify(exp)), "kty": "RSA",
                    "n": b64(binascii.unhexlify(re.sub(r"[\s:]", "", mod)))}
        self.thumb = b64(hashlib.sha256(json.dumps(self.jwk, sort_keys=True, separators=(",", ":")).encode()).digest())
        self.dir = self._get(directory_url)[0]
        self.kid = None

    def _get(self, url):
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return json.loads(r.read().decode()), r.headers

    def _nonce(self):
        req = urllib.request.Request(self.dir["newNonce"], method="HEAD", headers=UA)
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.headers["Replay-Nonce"]

    def post(self, url, payload, raw=False):
        protected = {"url": url, "alg": "RS256", "nonce": self._nonce()}
        protected.update({"kid": self.kid} if self.kid else {"jwk": self.jwk})
        p64 = b64(json.dumps(protected).encode())
        y64 = "" if payload is None else b64(json.dumps(payload).encode())
        sig = openssl(["dgst", "-sha256", "-sign", self.key], f"{p64}.{y64}".encode())
        body = json.dumps({"protected": p64, "payload": y64, "signature": b64(sig)}).encode()
        req = urllib.request.Request(url, data=body, headers={**UA, "Content-Type": "application/jose+json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read(); headers = r.headers; code = r.status
        except urllib.error.HTTPError as e:
            sys.exit(f"Let's Encrypt: {url} → {e.code}\n{e.read().decode(errors='replace')}")
        if raw:
            return data.decode(), headers
        return (json.loads(data.decode()) if data else {}), headers, code

    def wait(self, url, pending=("pending", "processing")):
        for _ in range(60):
            res, _, _ = self.post(url, None)
            if res["status"] not in pending:
                return res
            time.sleep(3)
        sys.exit(f"долго нет ответа: {url}")


def ensure_keys():
    os.makedirs(SSL_DIR, exist_ok=True)
    acc = os.path.join(SSL_DIR, "account.key")
    dom = os.path.join(SSL_DIR, "domain.key")
    for k in (acc, dom):
        if not os.path.exists(k):
            openssl(["genrsa", "-out", k, "2048" if k == dom else "4096"])
    csr = openssl(["req", "-new", "-sha256", "-key", dom, "-subj", "/CN=" + DOMAINS[0],
                   "-addext", "subjectAltName=" + ",".join("DNS:" + d for d in DOMAINS), "-outform", "DER"])
    return acc, dom, csr


def get_certificate(c, staging):
    acc, dom, csr = ensure_keys()
    acme = Acme(acc, DIRECTORY["staging" if staging else "prod"])
    # Учётная запись ACME без email; согласие с условиями Let's Encrypt (Subscriber Agreement).
    _, headers, _ = acme.post(acme.dir["newAccount"], {"termsOfServiceAgreed": True})
    acme.kid = headers["Location"]
    order, headers, _ = acme.post(acme.dir["newOrder"], {"identifiers": [{"type": "dns", "value": d} for d in DOMAINS]})
    order_url = headers["Location"]

    f = deploy_map.ftp_connect(c)
    deploy_map.ftp_mkdirs(f, "/.well-known/acme-challenge")
    placed = []
    try:
        for auth_url in order["authorizations"]:
            auth, _, _ = acme.post(auth_url, None)
            if auth["status"] == "valid":
                continue
            ch = next(x for x in auth["challenges"] if x["type"] == "http-01")
            token = re.sub(r"[^A-Za-z0-9_\-]", "_", ch["token"])
            remote = "/.well-known/acme-challenge/" + token
            f.storbinary("STOR " + remote, io.BytesIO(f"{token}.{acme.thumb}".encode()))
            placed.append(remote)
            check = f"http://{auth['identifier']['value']}/.well-known/acme-challenge/{token}"
            try:
                with urllib.request.urlopen(urllib.request.Request(check, headers=UA), timeout=30) as r:
                    ok = r.read().decode().strip() == f"{token}.{acme.thumb}"
            except Exception as e:  # noqa: BLE001
                ok = False; print("  проверочный файл не открывается:", e)
            print(f"  проверочный файл {'доступен' if ok else 'НЕ доступен'}: {check}")
            acme.post(ch["url"], {})
            res = acme.wait(auth_url)
            if res["status"] != "valid":
                sys.exit(f"проверка домена не прошла: {json.dumps(res, ensure_ascii=False)[:800]}")
            print(f"  домен {auth['identifier']['value']} подтверждён")
    finally:
        for r in placed:
            try: f.delete(r)
            except Exception: pass  # noqa: E701
        f.quit()

    acme.post(order["finalize"], {"csr": b64(csr)})
    order = acme.wait(order_url)
    if order["status"] != "valid":
        sys.exit(f"заказ не выполнен: {order}")
    pem, _ = acme.post(order["certificate"], None, raw=True)
    certs = re.findall(r"-----BEGIN CERTIFICATE-----.+?-----END CERTIFICATE-----", pem, re.S)
    leaf, chain = certs[0] + "\n", "\n".join(certs[1:]) + "\n"
    with open(os.path.join(SSL_DIR, "cert.pem"), "w") as fh: fh.write(leaf)  # noqa: E701
    with open(os.path.join(SSL_DIR, "chain.pem"), "w") as fh: fh.write(chain)  # noqa: E701
    print("  сертификат получен:", openssl(["x509", "-noout", "-enddate"], leaf.encode()).decode().strip())
    return leaf, chain, open(dom).read()


def install(c, cert, chain, key):
    for k in ("cpanel_host", "cpanel_user", "cpanel_api_token"):
        if not c.get(k):
            sys.exit(f"В deploy.local.json не заполнено поле {k} — сертификат получен, но не установлен "
                     f"(файлы в {SSL_DIR}).")
    url = f"https://{c['cpanel_host']}:2083/execute/SSL/install_ssl"
    data = urllib.parse.urlencode({"domain": DOMAINS[0], "cert": cert, "key": key, "cabundle": chain}).encode()
    req = urllib.request.Request(url, data=data, headers={
        **UA, "Authorization": f"cpanel {c['cpanel_user']}:{c['cpanel_api_token']}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        res = json.loads(r.read().decode())
    if not res.get("status"):
        sys.exit(f"cPanel не установил сертификат: {res.get('errors')}")
    print("  установлен в cPanel:", "; ".join(res.get("messages") or []) or "ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--staging", action="store_true")
    ap.add_argument("--no-install", action="store_true")
    ap.add_argument("--install-only", action="store_true", help="установить ранее полученный сертификат из .deploy/ssl")
    a = ap.parse_args()
    c = deploy_map.load_config()
    if a.install_only:
        rd = lambda n: open(os.path.join(SSL_DIR, n)).read()  # noqa: E731
        install(c, rd("cert.pem"), rd("chain.pem"), rd("domain.key"))
        print("готово: https://" + DOMAINS[0] + "/")
        return
    cert, chain, key = get_certificate(c, a.staging)
    if a.staging or a.no_install:
        print("установка пропущена" + (" (staging-сертификат не доверенный)" if a.staging else ""))
        return
    install(c, cert, chain, key)
    print("готово: https://" + DOMAINS[0] + "/ — продлить через ~60 дней этой же командой")


if __name__ == "__main__":
    main()
