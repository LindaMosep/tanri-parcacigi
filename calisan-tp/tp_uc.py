"""TP uygulamasinin sayfalari: moduller, paneller, yerdeki donanim. Yalniz 127.0.0.1:8099 + anahtar. 15T'de calisir, Redmi'ye adb reverse ile gider.
Modul listesi ve sema PC'den SSH ile okunur, kopyasi tp/veri'de durur; PC kapaliyken de acilir."""
import hmac, json, os, re, socket, subprocess, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
Y = os.path.dirname(os.path.abspath(__file__)); V = f"{Y}/veri"; A = f"{Y}/../beyin/anahtar"; PC = "/root/pc-kurtarma/pc.sh"; KAPI = 8099
AC = {"soz-ekrani": "http://127.0.0.1:8181/", "donanim-sema": "/donanim", "kai-code": "http://127.0.0.1:8173/", "bag-kontrol": "http://127.0.0.1:8150/1", "ekran": "http://127.0.0.1:8150/2", "panel": "/paneller", "flow": "/ac/flow"}
YERLER = ("sol", "orta", "sag", "telefon", "gozluk"); alindi = {"an": 0}


def al(uzak, ad, denetle):
    b = subprocess.run([PC, f"cat ~/Projects/{uzak}"], capture_output=True, timeout=40, stdin=subprocess.DEVNULL)
    if b.returncode or not denetle(b.stdout): return False
    y = f"{V}/{ad}"
    if not os.path.exists(y) or open(y, "rb").read() != b.stdout:
        with open(y + ".yeni", "wb") as f: f.write(b.stdout)
        os.replace(y + ".yeni", y)
    return True


def tazele():
    n = 0
    while True:
        try:
            if al("tanri-parcacigi/moduller.json", "moduller.json", lambda b: isinstance(json.loads(b)["moduller"], list)): alindi["an"] = time.time()
            if n % 15 == 0: al("donanim-sema/sema.html", "sema.html", lambda b: len(b) > 10000 and b"</html>" in b[-200:].lower() or len(b) > 100000)
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as e: print("tazelenmedi", type(e).__name__, flush=True)
        n += 1; time.sleep(120)


def panel(yol, v=None):
    q = urllib.request.Request("http://127.0.0.1:8172" + yol, None if v is None else json.dumps(v).encode(), {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(q, timeout=8).read())


class Uc(BaseHTTPRequestHandler):
    timeout = 15

    def ver(self, kod, b, tur="application/json; charset=utf-8", csp="default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'"):
        if not isinstance(b, bytes): b = json.dumps(b, ensure_ascii=False).encode()
        self.send_response(kod)
        for k, d in (("Content-Type", tur), ("Content-Length", str(len(b))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("Content-Security-Policy", csp)): self.send_header(k, d)
        self.end_headers(); self.wfile.write(b)

    def izin(self):
        m = re.search(r"(?:^|;\s*)kai=([\w-]+)", self.headers.get("Cookie", ""))
        return self.headers.get("Host") in (f"localhost:{KAPI}", f"127.0.0.1:{KAPI}") and bool(m) and hmac.compare_digest(m[1].encode(), open(A).read().strip().encode())

    def do_GET(self):
        if self.path == "/Lexend.ttf": return self.ver(200, open(f"{Y}/Lexend.ttf", "rb").read(), "font/ttf")
        if not self.izin(): return self.ver(401, "Bu sayfa TP uygulamasından açılır.".encode(), "text/plain; charset=utf-8")
        if self.path in ("/moduller", "/paneller", "/donanim"): return self.ver(200, open(f"{Y}/tp.html", "rb").read(), "text/html; charset=utf-8")
        if self.path == "/api/moduller":
            try: m = json.load(open(f"{V}/moduller.json", encoding="utf-8"))["moduller"]
            except (OSError, ValueError, KeyError): m = []
            return self.ver(200, {"an": alindi["an"], "moduller": [{k: x.get(k) for k in ("ad", "ne", "durum")} | {"ac": AC.get(str(x.get("yer")).split("/")[-1], "")} for x in m]})
        if self.path == "/api/muzik":
            try: v = json.load(open(f"{Y}/../ses/calan.json", encoding="utf-8"))
            except (OSError, ValueError): v = {}
            return self.ver(200, v if time.time() - v.get("an", 0) < 15 else {})
        if self.path == "/api/kulaklik":
            try: v = json.load(open(f"{Y}/../ses/kulaklik.json", encoding="utf-8"))
            except (OSError, ValueError): v = {}
            return self.ver(200, v if time.time() - v.get("an", 0) < 60 else {})
        if self.path == "/api/paneller":
            try: return self.ver(200, panel("/durum"))
            except (OSError, ValueError): return self.ver(503, {"mesaj": "PC'ye ulaşamadım."})
        if self.path == "/sema":
            if not os.path.exists(f"{V}/sema.html"): return self.ver(404, "Şema henüz PC'den alınmadı.".encode(), "text/plain; charset=utf-8")
            return self.ver(200, open(f"{V}/sema.html", "rb").read(), "text/html; charset=utf-8", "sandbox allow-scripts; default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; font-src data:")
        self.ver(404, {"mesaj": "yok"})

    def do_POST(self):
        if not self.izin() or self.headers.get("X-Tp") != "1": return self.ver(401, {"mesaj": "yetkisiz"})
        try:
            n = int(self.headers.get("Content-Length") or 0); g = json.loads(self.rfile.read(n)) if 0 < n < 500 else {}
            if self.path == "/api/muzik":
                if g.get("ne") not in ("degistir", "sonraki", "onceki"): return self.ver(400, {"mesaj": "geçersiz"})
                with socket.socket(socket.AF_UNIX) as s: s.settimeout(3); s.connect(f"{Y}/../ses/kumanda.sock"); s.sendall(json.dumps({"ne": g["ne"]}).encode()); return self.ver(200, {"mesaj": s.recv(200).decode()})
            if self.path == "/api/kulaklik":
                if g.get("ne") not in ("bagla", "oto"): return self.ver(400, {"mesaj": "geçersiz"})
                with socket.socket(socket.AF_UNIX) as s: s.settimeout(40); s.connect(f"{Y}/../ses/kulaklik.sock"); s.sendall(json.dumps({"ne": g["ne"], "ad": str(g.get("ad"))[:80], "acik": g.get("acik") is True}, ensure_ascii=False).encode()); return self.ver(200, {"mesaj": s.recv(300).decode()})
            if self.path != "/api/tasi" or g.get("yer") not in YERLER or not re.fullmatch(r"[\w-]{1,30}", str(g.get("panel"))): return self.ver(400, {"mesaj": "geçersiz"})
            self.ver(200, panel("/tasi", {"panel": g["panel"], "yer": g["yer"]}))
        except ValueError: self.ver(400, {"mesaj": "geçersiz"})
        except OSError: self.ver(503, {"mesaj": "Ulaşamadım, birazdan dene."})

    def log_message(self, *a): pass


if __name__ == "__main__":
    os.makedirs(V, mode=0o700, exist_ok=True); threading.Thread(target=tazele, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", KAPI), Uc).serve_forever()
