"""Kai Code (8173) ve Bag haritasi (8150) icin kapi. Telefonun 127.0.0.1'ine her uygulama erisebilir; bu yuzden yalniz TP'nin
penceresindeki cerezi tasiyan istek gecer. PC'ye giden SSH tuneli port degil, yalniz bu kullaniciya acik soket dosyasidir."""
import hashlib, hmac, os, re, socket, subprocess, threading, time
Y = os.path.dirname(os.path.abspath(__file__)); V = f"{Y}/veri"; KAPILAR = {8173: ("GET", "POST"), 8150: ("GET",)}


def anahtar(): return hmac.new(open(f"{Y}/../beyin/anahtar").read().strip().encode(), b"tp-kapi", hashlib.sha256).hexdigest()


def tunel():
    os.makedirs(V, mode=0o700, exist_ok=True)
    while True:
        subprocess.run(["ssh", "-i", "/root/pc-kurtarma/kopru/anahtar", "-N", "-o", "BatchMode=yes", "-o", "ConnectTimeout=6", "-o", "ServerAliveInterval=10", "-o", "ExitOnForwardFailure=yes",
                        "-o", "StreamLocalBindUnlink=yes", "-o", "StreamLocalBindMask=0177", *[x for k in KAPILAR for x in ("-L", f"{V}/{k}.sock:127.0.0.1:{k}")], "kubuntu@<ag-adresi>"], stdin=subprocess.DEVNULL)
        time.sleep(5)


def ret(c, kod, m):
    b = m.encode(); c.sendall(f"HTTP/1.1 {kod} X\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Length: {len(b)}\r\nConnection: close\r\n\r\n".encode() + b)


def gecir(c, kapi):
    p = None
    try:
        c.settimeout(10); b = b""
        while b"\r\n\r\n" not in b:
            x = c.recv(8192)
            if not x or len(b) > 32768: return
            b += x
        bas, govde = b.split(b"\r\n\r\n", 1); s = bas.decode("latin-1").split("\r\n"); h = [l.split(":", 1) for l in s[1:]]
        if any(len(x) != 2 or not re.fullmatch(r"[\w-]+", x[0]) for x in h): return ret(c, 400, "Geçersiz istek.")
        a = lambda ad: [d.strip() for k, d in h if k.lower() == ad]
        ist = re.fullmatch(r"([A-Z]+) (/\S*) HTTP/1\.[01]", s[0]); cer = re.search(r"(?:^|;\s*)tp=(\w+)", "; ".join(a("cookie")))
        if not ist or ist[1] not in KAPILAR[kapi] or a("host") != [f"127.0.0.1:{kapi}"] or a("transfer-encoding") or len(a("content-length")) > 1: return ret(c, 403, "İzin yok.")
        if not cer or not hmac.compare_digest(cer[1], anahtar()): return ret(c, 403, "Bu sayfa yalnız TP uygulamasından açılır.")
        n = a("content-length"); n = int(n[0]) if n and n[0].isdigit() else 0
        if n > 2**20 or len(govde) > n: return ret(c, 400, "Geçersiz istek.")
        p = socket.socket(socket.AF_UNIX); p.settimeout(10)
        try: p.connect(f"{V}/{kapi}.sock")
        except OSError: return ret(c, 503, "PC'ye ulaşamadım.")
        p.sendall("\r\n".join([s[0]] + [f"{k}:{d}" for k, d in h if k.lower() not in ("cookie", "connection", "keep-alive")] + ["Connection: close", "", ""]).encode("latin-1") + govde); n -= len(govde)
        while n > 0:
            x = c.recv(min(n, 65536))
            if not x: return
            p.sendall(x); n -= len(x)
        p.settimeout(90); c.settimeout(30)  # canli akis (event-stream) uzun sure sessiz kalabilir
        while x := p.recv(65536): c.sendall(x)
    except OSError: pass
    finally:
        c.close()
        if p: p.close()


def dinle(kapi):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", kapi)); s.listen(16)
    while True:
        c, _ = s.accept(); threading.Thread(target=gecir, args=(c, kapi), daemon=True).start()


if __name__ == "__main__":
    for k in KAPILAR: threading.Thread(target=dinle, args=(k,), daemon=True).start()
    tunel()
