#!/usr/bin/env python3
"""Parcacik agi: Tanri Parcacigi'nin kendi sifreli agi. Coin, para, dis sunucu yok.
python3 -I ag.py kur AD [makine:kapi]   parcacik olustur ve matrise ekle
python3 -I ag.py ac AD                  parcacigi dinlemeye ac
python3 -I ag.py is AD TUR [VERI]       isi agda o turu yapabilen bir parcaciga yaptir
python3 -I ag.py matris AD              kim kime ulasiyor, kimin hangi imzalari var
python3 -I ag.py cikar AD               parcacigi matristen cikar
python3 -I ag.py hub AD [a,b]           uyenin hublari (yayin gorunurlugu); ad yazilmazsa bosalir"""
import base64, datetime, fcntl, hashlib, json, os, re, shutil, socket, socketserver, ssl, sys, threading
from pathlib import Path
from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.append(str(Path(__file__).resolve().parent.parent / "parcacik-ikiz"))
try: from ikiz import yaris   # ikiz molekuller; klasoru yoksa is sirayla denenir
except ImportError: yaris = None
import benzer, beyin, canli, cli, codec, derle, emir, gecmis, kaynak, kisilik, kod, profil, skor, tasarim

VERI = Path(os.environ.get("AG_VERI", Path(__file__).resolve().parent / "veri"))
SINIR, SURE = 1 << 20, 5
# Imzanin atildigi surum: elle verilen numara + bu dosyanin kisa ozeti (kod degisince degisir).
SURUM = "1.1 (" + hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:7] + ")"
IMZA_SINIRI = 20   # parcacik basina tutulan satir; ayni is ve surum tek satirda sayilir

# Agda yapilabilen isler yalniz bunlar. Agdan gelen hicbir sey komut olarak calismaz.
ISLER = {
    "yanki": lambda v: v,
    "yayin-al": canli.al,             # canli yayin parcasi (asil yol: canli.ver), yalniz okuma
    "ozet": lambda v: hashlib.sha256(str(v).encode()).hexdigest(),
    "durum": lambda v: {"yuk": round(os.getloadavg()[0], 2), "bos_gb": round(shutil.disk_usage("/").free / 1e9, 1)},
    "tasarim-liste": tasarim.liste,   # moduller: tasarim arsivi, yalniz okuma
    "tasarim-al": tasarim.al,
    "beyin-liste": beyin.liste,        # tasarim beyni modulleri, yalniz okuma
    "beyin-al": beyin.al,
    "gecmis-liste": gecmis.liste,     # projelerin git dallari ve eski halleri, yalniz okuma
    "gecmis-al": gecmis.al,
    "kod-liste": kod.harita,          # Kai Code modulleri ve tasarim baglari, yalniz okuma
    "kod-al": kod.al,
    "cli-liste": cli.bolum,            # matrisin CLI bolumu, yalniz okuma
    "codec-liste": codec.liste,        # imzali codec sozlukleri, yalniz okuma
    "sohbet-derle": derle.sohbet,      # sahibin sohbeti, yalniz okuma
    "soru-derle": derle.sorular,       # sorular ve cevaplari, yalniz okuma
    "kisilik-al": kisilik.al,           # kisinin acik bolumleri, yalniz okuma
    "profil-al": profil.al,            # sahibin profili, yalniz okuma
    "skor-liste": skor.liste,          # is skorlari, her istekte yeniden hesaplanir
    "emir-liste": emir.liste,          # imza istenmeyen yerel emirler, yalniz okuma
}

def uyeler():
    return {p.stem: json.loads(p.read_text()) for p in sorted((VERI / "matris").glob("*.json"))}

def govde(k):
    return json.dumps({a: k[a] for a in ("kim", "tur", "surum", "ilk", "son", "adet")}, sort_keys=True).encode()

def imzala(ad, tur, eski=None):
    """'<kim> buradaydi' kaydi: hangi is, hangi surum, ne zaman. Parcacigin kendi anahtariyla imzalanir."""
    an = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    k = {"kim": ad, "tur": tur, "surum": SURUM, "ilk": eski["ilk"] if eski else an, "son": an,
         "adet": eski["adet"] + 1 if eski else 1}
    anahtar = serialization.load_pem_private_key((VERI / "anahtar" / ad / "anahtar.pem").read_bytes(), None)
    return {**k, "imza": base64.b64encode(anahtar.sign(govde(k))).decode()}

def gecerli(k, ad, kimlik):
    try:
        if k["kim"] != ad: return False
        x509.load_pem_x509_certificate(kimlik.encode()).public_key().verify(base64.b64decode(k["imza"]), govde(k))
        return True
    except (InvalidSignature, KeyError, TypeError, ValueError): return False

def defter(ad):
    """Parcacigin is imzalari. Katilma imzasi burada degil, matristeki uye dosyasinda."""
    try: return json.loads((VERI / "imza" / f"{ad}.json").read_text())
    except (OSError, ValueError): return []

def isle(ad, tur):
    """Yapilan isi deftere imzayla ekler. En yeni IMZA_SINIRI satir kalir."""
    (VERI / "imza").mkdir(parents=True, exist_ok=True)
    with open(VERI / "imza" / f"{ad}.kilit", "w") as kilit:
        fcntl.flock(kilit, fcntl.LOCK_EX)
        L = defter(ad)
        eski = next((k for k in L if k["tur"] == tur and k["surum"] == SURUM), None)
        L = [imzala(ad, tur, eski)] + [k for k in L if k is not eski]
        gecici = VERI / "imza" / f"{ad}.gecici"
        gecici.write_text(json.dumps(L[:IMZA_SINIRI], ensure_ascii=False)); os.replace(gecici, VERI / "imza" / f"{ad}.json")

def imzalar(ad, liste=None):
    """Matristeki kimlikle dogrulanan imzalar; tutmayan satir gosterilmez. liste yoksa yerel defter."""
    u = uyeler().get(ad)
    if not u: return []
    L = defter(ad) if liste is None else liste
    if not isinstance(L, list): L = []
    katildi = [u["imza"]] if "imza" in u else []
    return [k for k in L[:IMZA_SINIRI] + katildi if gecerli(k, ad, u["kimlik"])]

def agdan_imzalar(ad, m):
    """matris(ad) ciktisindaki herkesin imzalari. Kapali parcaciktan yalniz katilma imzasi gorunur."""
    def biri(h):
        if h == ad: return imzalar(h)
        if m[h] is None: return imzalar(h, [])
        try: return imzalar(h, sor(ad, h, {"tur": "imza"}))
        except (OSError, ValueError, KeyError): return imzalar(h, [])
    return {h: biri(h) for h in m}

def okunur(k):
    an = datetime.datetime.fromisoformat(k["son"]).strftime("%d.%m.%Y %H:%M")
    return f"{k['kim']} buradaydı: {k['tur']}, sürüm {k['surum']}, {an}" + (f", {k['adet']} kez" if k["adet"] > 1 else "")

def kur(ad, adres="127.0.0.1:8940"):
    if not re.fullmatch(r"[a-z0-9-]{1,32}", ad): raise SystemExit("Ad: küçük harf, rakam, tire.")
    makine, _, kapi = adres.rpartition(":")
    if not makine or not kapi.isdigit(): raise SystemExit("Adres makine:kapı biçiminde olmalı.")
    ev, uye = VERI / "anahtar" / ad, VERI / "matris" / f"{ad}.json"
    if ev.exists() or uye.exists(): raise SystemExit(f"{ad} zaten var.")
    ev.mkdir(parents=True, mode=0o700); uye.parent.mkdir(parents=True, exist_ok=True)
    k = Ed25519PrivateKey.generate()
    isim = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, ad)])
    simdi = datetime.datetime.now(datetime.timezone.utc)
    s = (x509.CertificateBuilder().subject_name(isim).issuer_name(isim).public_key(k.public_key())
         .serial_number(x509.random_serial_number()).not_valid_before(simdi - datetime.timedelta(days=1))
         .not_valid_after(simdi + datetime.timedelta(days=3650))
         .add_extension(x509.BasicConstraints(ca=False, path_length=None), True).sign(k, None))
    pem = s.public_bytes(serialization.Encoding.PEM).decode()
    with os.fdopen(os.open(ev / "anahtar.pem", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
        f.write(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    (ev / "kimlik.pem").write_text(pem)
    uye.write_text(json.dumps({"makine": makine, "kapi": int(kapi), "kimlik": pem, "isler": list(ISLER),
                               "imza": imzala(ad, "katıldı")}, indent=1, ensure_ascii=False))

def baglam(ad, sunucu):
    """TLS 1.3, iki taraf da kimlik gosterir. Matris her baglantida yeniden okunur."""
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if sunucu else ssl.PROTOCOL_TLS_CLIENT)
    c.minimum_version = ssl.TLSVersion.TLSv1_3
    c.check_hostname = False
    c.verify_mode = ssl.CERT_REQUIRED
    ev = VERI / "anahtar" / ad
    c.load_cert_chain(ev / "kimlik.pem", ev / "anahtar.pem")
    c.load_verify_locations(cadata="".join(u["kimlik"] for u in uyeler().values()))
    return c

def kim(tls):
    """Karsidaki, matristeki kimliklerden birinin tam kendisi olmali."""
    der = tls.getpeercert(binary_form=True)
    return next((a for a, u in uyeler().items() if ssl.PEM_cert_to_DER_cert(u["kimlik"]) == der), None)

def oku(f):
    s = f.readline(SINIR + 1)
    if not s.endswith(b"\n"): raise OSError("eksik ya da çok büyük ileti")
    return json.loads(s)

def yaz(tls, d):
    s = json.dumps(d).encode() + b"\n"
    if len(s) > SINIR: raise ValueError("ileti çok büyük")
    tls.sendall(s)

def sor(ad, hedef, istek, sure=SURE):
    u = uyeler()[hedef]
    with socket.create_connection((u["makine"], u["kapi"]), timeout=sure) as s:
        with baglam(ad, False).wrap_socket(s) as t:
            if kim(t) != hedef: raise OSError("karşıdaki beklenen parçacık değil")
            yaz(t, istek)
            with t.makefile("rb") as f: c = oku(f)
    if "hata" in c: raise OSError(c["hata"])
    return c["sonuc"]

def ulasir(ad, hedef):
    try: return sor(ad, hedef, {"tur": "selam"}, 2) == hedef
    except (OSError, ValueError, KeyError): return False

def satir(ad):
    return {h: ulasir(ad, h) for h in uyeler() if h != ad}

def matris(ad):
    m = {ad: satir(ad)}
    for h, var in m[ad].items():
        try: m[h] = sor(ad, h, {"tur": "satir"}, 30) if var else None
        except (OSError, ValueError): m[h] = None
    return m

def is_ver(ad, tur, veri=None):
    """Turu yapabilenlerden en bostaki ikisi birlikte yapar; baskasi yoksa kendisi aga sorulmadan yapmaz."""
    adaylar = [h for h, u in uyeler().items() if h != ad and tur in u["isler"]]
    gonder = lambda h: sor(ad, h, {"tur": "is", "is": tur, "veri": veri})
    if yaris:
        h, c = yaris(adaylar, lambda h: sor(ad, h, {"tur": "yuk"}, 2), gonder)
        return {"yapan": h, "sonuc": c}
    hata = "bu işi yapabilen parçacık yok"
    for h in adaylar:
        try: return {"yapan": h, "sonuc": gonder(h)}
        except (OSError, ValueError) as e: hata = f"{h}: {e}"
    raise OSError(hata)

class Sunucu(socketserver.ThreadingTCPServer):
    allow_reuse_address = daemon_threads = True

    def __init__(self, ad):
        self.ad, self.yer = ad, threading.BoundedSemaphore(16)
        self.mesgul, self.sayac = 0, threading.Lock()   # elindeki is sayisi
        u = uyeler()[ad]
        super().__init__((u["makine"], u["kapi"]), Is)

class Is(socketserver.BaseRequestHandler):
    def handle(self):
        ad = self.server.ad
        if not self.server.yer.acquire(blocking=False): return
        try:
            self.request.settimeout(SURE)
            with baglam(ad, True).wrap_socket(self.request, server_side=True) as t:
                if not kim(t): return
                with t.makefile("rb") as f: i = oku(f)
                try:
                    if i["tur"] == "selam": c = {"sonuc": ad}
                    elif i["tur"] == "yuk": c = {"sonuc": self.server.mesgul}
                    elif i["tur"] == "satir": c = {"sonuc": satir(ad)}
                    elif i["tur"] == "benzer": c = {"sonuc": benzer.yanit(VERI, ad, i.get("beyin"))}
                    elif i["tur"] == "imza": c = {"sonuc": defter(ad)[:IMZA_SINIRI]}
                    elif i["tur"] == "kaynak": c = {"sonuc": kaynak.yanit(VERI, ad, kim(t), i)}
                    elif i["tur"] == "bul":
                        c = {"sonuc": canli.yayinlar(VERI, uyeler(), ad, kim(t)) if "yayin-al" in uyeler()[ad]["isler"] else []}
                    elif i["tur"] == "is" and i["is"] == "yayin-al" and "yayin-al" in uyeler()[ad]["isler"]:
                        c = {"sonuc": canli.ver(VERI, uyeler(), ad, kim(t), i.get("veri"))}
                        if c["sonuc"]["yayin"]: isle(ad, i["is"])
                    elif i["tur"] == "is" and i["is"] in uyeler()[ad]["isler"]: 
                        with self.server.sayac: self.server.mesgul += 1
                        try: c = {"sonuc": ISLER[i["is"]](i.get("veri"))}
                        finally:
                            with self.server.sayac: self.server.mesgul -= 1
                        isle(ad, i["is"])
                    else: c = {"hata": "bu iş burada yapılmıyor"}
                    yaz(t, c)
                except (KeyError, TypeError, ValueError, MemoryError): yaz(t, {"hata": "bozuk istek"})
        except (OSError, ValueError): pass  # yabanci, bozuk ya da yarim baglanti: sessizce kapanir
        finally: self.server.yer.release()

def main(a):
    if len(a) < 2: raise SystemExit(__doc__)
    komut, ad, ek = a[0], a[1], a[2:]
    if komut == "kur": kur(ad, *ek[:1]); return print(f"{ad} matrise eklendi.")
    if ad not in uyeler(): raise SystemExit(f"{ad} matriste yok.")
    if komut == "hub":
        y = VERI / "matris" / f"{ad}.json"
        h = [x for x in ",".join(ek).split(",") if x]
        if not all(re.fullmatch(r"[a-z0-9-]{1,32}", x) for x in h): raise SystemExit("Hub adı: küçük harf, rakam, tire.")
        y.write_text(json.dumps({**json.loads(y.read_text()), "hublar": h}, indent=1, ensure_ascii=False))
        print(f"{ad} hubları: {', '.join(h) or 'yok'}")
    elif komut == "ac":
        with Sunucu(ad) as s: s.serve_forever()
    elif komut == "is" and ek:
        try: print(json.dumps(is_ver(ad, ek[0], ek[1] if ek[1:] else None), ensure_ascii=False))
        except OSError as e: raise SystemExit(f"İş yapılamadı: {e}")
    elif komut == "matris":
        m = matris(ad)
        g = max(map(len, m)) + 2
        print("".ljust(g) + "".join(h.ljust(g) for h in sorted(m)))
        for s in sorted(m):
            print(s.ljust(g) + "".join(("·" if h == s else "?" if m[s] is None else "var" if m[s].get(h) else "yok").ljust(g) for h in sorted(m)))
        print("\nİmzalar")
        for h, L in sorted(agdan_imzalar(ad, m).items()):
            print(*[okunur(k) for k in L] or [f"{h}: imza yok"], sep="\n")
    elif komut == "cikar":
        (VERI / "matris" / f"{ad}.json").unlink(); print(f"{ad} matristen çıkarıldı.")
    else: raise SystemExit(__doc__)

if __name__ == "__main__":
    main(sys.argv[1:])
