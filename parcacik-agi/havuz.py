#!/usr/bin/env python3
"""Tanri Parcacigi ortak havuzu: bilgisayar, telefon ve yerel yapay zeka katilir. Bu tek dosya yeter.

Havuzu tutan:
  python3 havuz.py ac [makine:kapi]        havuzu ac (yazilmazsa 127.0.0.1:8945, yalniz bu cihaz)
  python3 havuz.py davet [makine:kapi]     tek kisilik, 24 saatlik davet kodu
  python3 havuz.py cikar AD                uyeyi cikar
  python3 havuz.py onayla AD MODEL         uyenin bu yapay zekasina soru gitsin
  python3 havuz.py onay-kaldir AD          onayi geri al
  python3 havuz.py maas MIKTAR [AD]        beyinlerin gunluk token maasi (AD: yalniz onunki)
Katilan:
  python3 havuz.py katil KOD AD            havuza uye ol
  python3 havuz.py kat [--ai ADRES]        cihazi havuza ver (Ctrl+C: ceker)
  python3 havuz.py ayril                   uyeligi bitir
Ikisi de:
  python3 havuz.py sor "soru"              havuzdaki bir yapay zekaya sor
  python3 havuz.py beyin                   beynim: yonerge, maas, bakiye
  python3 havuz.py beyin kur "yonerge"     beynini kur ya da degistir (beyin sil: kaldir)
  python3 havuz.py beyin sor "soru"        kendi beynine sor
  python3 havuz.py durum                   kim bagli, ne katiyor
  python3 havuz.py secim                   hangi dis yapay zekalar ekli
  python3 havuz.py oy AD evet|hayir|geri   AD eklensin mi (kisi basina tek oy)

Havuzdan gelen hicbir sey komut olarak calismaz. Yapay zeka yalniz bu cihazda calisan
modeldir; abonelik ve anahtar havuza girmez. Havuzu tutanin onaylamadigi yapay zekaya
soru gitmez, cevabi alinmaz. Model adini uyenin cihazi bildirir: onay aslinda uyeye guvendir."""
import base64, hashlib, hmac, http.client, json, os, platform, re, secrets, socket, socketserver, ssl, sys, threading, time
from pathlib import Path
from urllib.parse import urlsplit

# Ikiz molekuller ayri bir moduldur; yoksa (ya da indirilen tek dosyada) is sirayla verilir.
sys.path.append(str(Path(__file__).resolve().parent.parent / "parcacik-ikiz"))
try: from ikiz import sec
except ImportError:
    def sec(isler, ad, turler, an):
        return next(((no, s) for no, s in isler.items()
                     if (s["durum"] == "bekliyor" or (s["durum"] == "verildi" and s["son"] < an))
                     and s["tur"] in turler and s["veren"] != ad and ad not in s.get("dusen", ())), None)

VERI = Path(os.environ.get("HAVUZ_VERI", Path(__file__).resolve().parent / "veri" / "havuz"))   # havuzu tutanin
EV = Path(os.environ.get("HAVUZ_EV", Path.home() / ".config" / "tp-havuz"))                      # katilanin
ADRES = "127.0.0.1:8945"
SINIR = 1 << 18        # bir iletinin en buyuk boyu
SORU_SINIRI = 8000     # harf
CEVAP_SINIRI = 32000
BEKLE = 20             # is bekleyen uyenin tek istekte bekledigi sure
CANLI = 60             # bu kadar saniyedir ses vermeyen uye bagli sayilmaz
IS_SURESI = 300        # uye bu surede donmezse is baskasina gider
ACIK_IS = 4            # uye basina ayni anda bekleyen soru

# ---------- ortak ----------

def ozet(s):
    return hashlib.sha256(s.encode() if isinstance(s, str) else s).hexdigest()

def yaz_dosya(yol, veri):
    yol.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    g = yol.with_name(yol.name + ".yeni")
    with os.fdopen(os.open(g, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        f.write(veri if isinstance(veri, str) else json.dumps(veri, ensure_ascii=False, indent=1))
    os.replace(g, yol)

def oku_json(yol, yoksa):
    try: return json.loads(yol.read_text(encoding="utf-8"))
    except FileNotFoundError: return yoksa

def adres_coz(a):
    makine, _, kapi = a.rpartition(":")
    if not makine or not kapi.isdigit() or not 0 < int(kapi) < 65536: raise SystemExit("Adres makine:kapı biçiminde olmalı.")
    return makine, int(kapi)

def temiz(s):
    """Baskasinin yazdigi metin ekrana denetim karakteri basamasin."""
    return "".join(c for c in str(s) if c in "\n\t" or c.isprintable())

def sor_havuz(adres, parmak, istek, sure=BEKLE + 10):
    """Havuza tek istek. Sertifika davet kodundaki parmak iziyle birebir tutmali."""
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    c.minimum_version = ssl.TLSVersion.TLSv1_3
    c.check_hostname, c.verify_mode = False, ssl.CERT_NONE   # dogrulama asagida, parmak iziyle
    with socket.create_connection(adres_coz(adres), timeout=sure) as s, c.wrap_socket(s) as t:
        if not hmac.compare_digest(ozet(t.getpeercert(binary_form=True)), parmak):
            raise OSError("karşıdaki bu havuz değil")
        t.sendall(json.dumps(istek).encode() + b"\n")   # kimlik ancak dogrulamadan sonra gider
        with t.makefile("rb") as f: satir = f.readline(SINIR + 1)
    if not satir.endswith(b"\n"): raise OSError("havuz cevap vermedi")
    c = json.loads(satir)
    if "hata" in c: raise OSError(temiz(c["hata"]))
    return c["sonuc"]

# ---------- havuzu tutan ----------

def sertifika():
    """Ilk acilista havuzun kendi sertifikasi. 'cryptography' yalniz havuzu tutana gerekir."""
    crt, key = VERI / "havuz.crt", VERI / "havuz.key"
    if not (crt.exists() and key.exists()):
        import datetime
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        k = ec.generate_private_key(ec.SECP256R1())
        isim = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "tp-havuz")])
        an = datetime.datetime.now(datetime.timezone.utc)
        s = (x509.CertificateBuilder().subject_name(isim).issuer_name(isim).public_key(k.public_key())
             .serial_number(x509.random_serial_number()).not_valid_before(an - datetime.timedelta(days=1))
             .not_valid_after(an + datetime.timedelta(days=3650)).sign(k, hashes.SHA256()))
        yaz_dosya(key, k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode())
        yaz_dosya(crt, s.public_bytes(serialization.Encoding.PEM).decode())
    return crt, key

def parmak_izi():
    return ozet(ssl.PEM_cert_to_DER_cert(sertifika()[0].read_text()))

def yonetici():
    y = VERI / "yonetici"
    if not y.exists(): yaz_dosya(y, secrets.token_urlsafe(32))
    return y.read_text()

def davet(adres=None):
    adres = adres or oku_json(VERI / "adres.json", ADRES)
    adres_coz(adres)
    sir = secrets.token_urlsafe(18)
    yaz_dosya(VERI / "davet" / f"{ozet(sir)}.json", {"son": time.time() + 86400})
    paket = json.dumps({"a": adres, "p": parmak_izi(), "s": sir}).encode()
    return base64.urlsafe_b64encode(paket).decode().rstrip("=")

def uyeler():
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((VERI / "uye").glob("*.json"))}

def cikar(ad):
    if ad not in uyeler(): raise SystemExit(f"{temiz(ad)} havuzda yok.")
    (VERI / "uye" / f"{ad}.json").unlink()
    import maas
    maas.sil(VERI, ad)

def onayla(ad, model):
    """Uyenin tek bir modelini onaylar; model None ise onay kalkar. Agdan cagrilamaz."""
    u = uyeler().get(ad)
    if u is None: raise SystemExit(f"{temiz(ad)} havuzda yok.")
    if model and sohbet_yz(model): raise SystemExit("Sohbet uygulaması modeli havuza bağlanamaz.")
    u.pop("onayli", None)
    if model: u["onayli"] = temiz(model)[:80]
    yaz_dosya(VERI / "uye" / f"{ad}.json", u)

def onayli(ad, model):
    return bool(model) and not sohbet_yz(model) and uyeler().get(ad, {}).get("onayli") == model

class Havuz(socketserver.ThreadingTCPServer):
    allow_reuse_address = daemon_threads = True

    def __init__(self, adres=ADRES):
        self.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.tls.minimum_version = ssl.TLSVersion.TLSv1_3
        self.tls.load_cert_chain(*sertifika())
        yonetici()
        self.kilit = threading.Condition()
        self.isler = {}    # no -> {tur, veri, veren, durum, yapan, son, sonuc}
        self.gorulen = {}  # ad -> {an, cihaz}
        self.bitenler = {}  # no -> isi tutmus uyeler; gec kalan ikiz hata almasin
        self.yer = threading.BoundedSemaphore(64)
        super().__init__(adres_coz(adres), Istek)

    def kim(self, kimlik):
        if not isinstance(kimlik, str): return None
        if hmac.compare_digest(kimlik.encode(), yonetici().encode()): return ""   # havuzu tutan
        o = ozet(kimlik)
        return next((ad for ad, u in uyeler().items() if hmac.compare_digest(u["ozet"], o)), None)

    def defter(self, **satir):
        """Yapilan her isin ham kaydi: kim, ne, kac saniye. Soru ve cevap yazilmaz."""
        with open(VERI / "defter.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"an": round(time.time()), **satir}, ensure_ascii=False) + "\n")

    def katil(self, i):
        ad, sir, kimlik = i["ad"], i["davet"], i["kimlik"]
        if not (isinstance(ad, str) and re.fullmatch(r"[a-z0-9-]{1,32}", ad)): raise Red("Ad: küçük harf, rakam, tire.")
        if not (isinstance(kimlik, str) and len(kimlik) >= 32): raise Red("bozuk istek")
        with self.kilit:
            y = VERI / "davet" / f"{ozet(str(sir))}.json"
            d = oku_json(y, None)
            if not d or d["son"] < time.time(): raise Red("Davet kodu geçersiz, kullanılmış ya da süresi dolmuş.")
            if ad in uyeler(): raise Red("Bu ad alınmış, başka ad seç.")
            y.unlink()
            yaz_dosya(VERI / "uye" / f"{ad}.json", {"ozet": ozet(kimlik), "katildi": round(time.time())})
        return ad

    def al(self, ad, i):
        """Uye is ister. Yalniz bildirdigi turden is alir."""
        c = i.get("cihaz") if isinstance(i.get("cihaz"), dict) else {}
        cihaz = {"sistem": temiz(c.get("sistem", ""))[:40], "cekirdek": c.get("cekirdek") if isinstance(c.get("cekirdek"), int) else 0,
                 "model": temiz(c.get("model") or "")[:80]}
        bitis = time.time() + min(max(float(i.get("bekle", BEKLE)), 0), BEKLE)
        with self.kilit:
            self.birak_hepsi(ad)   # yeni is isteyen uyenin elinde is yoktur (yeniden baslamis olabilir)
            while True:
                an = time.time()
                turler = {"ozet"} | ({"soru"} if onayli(ad, cihaz["model"]) else set())   # beklerken onay degisebilir
                self.gorulen[ad] = {"an": an, "cihaz": cihaz}
                secilen = sec(self.isler, ad, turler, an)
                if secilen:
                    no, s = secilen
                    s.setdefault("basladi", {})[ad] = an
                    s.setdefault("yapanlar", set()).add(ad)
                    s.update(durum="verildi", son=an + IS_SURESI)
                    self.kilit.notify_all()   # bekleyen bostakiler ikiz olabilsin
                    return {"no": no, "tur": s["tur"], "veri": s["veri"]}
                if an >= bitis: return None
                self.kilit.wait(bitis - an)

    def cek(self, ad, s):
        """Uyeyi isten ceker; kimse kalmadiysa is hemen baskasina isinlanir."""
        s["yapanlar"].discard(ad)
        if not s["yapanlar"]: s["durum"] = "bekliyor"
        self.kilit.notify_all()

    def birak_hepsi(self, ad):
        for s in self.isler.values():
            if s["durum"] == "verildi" and ad in s["yapanlar"]: self.cek(ad, s)

    def birak(self, ad, i):
        with self.kilit:
            s = self.isler.get(i.get("no"))
            if s and s["durum"] == "verildi" and ad in s["yapanlar"]:
                s["basladi"].pop(ad, None)
                self.cek(ad, s)
        return True

    def baskasi_var(self, ad, s):
        """Isi devralabilecek, su an bagli baska bir uye var mi."""
        an, uye = time.time(), uyeler()
        return any(b != ad and b != s["veren"] and b in uye and b not in s.get("dusen", ()) and an - g["an"] < CANLI
                   and (s["tur"] != "soru" or onayli(b, g["cihaz"]["model"])) for b, g in self.gorulen.items())

    def ver(self, ad, i):
        with self.kilit:
            no = i.get("no")
            s = self.isler.get(no)
            if (s is None and ad in self.bitenler.get(no, ())) or (s and s["durum"] == "bitti" and ad in s["basladi"]):
                return True   # ikizi once bitirdi: cevap atilir, hata yok
            if not s or s["durum"] == "bitti" or ad not in s.get("basladi", {}): raise Red("bu iş sende değil")
            if s["tur"] == "soru" and not onayli(ad, self.gorulen[ad]["cihaz"]["model"]):
                s["basladi"].pop(ad)
                self.cek(ad, s)
                raise Red("yapay zekân onaylı değil")
            tamam, sonuc = i.get("tamam") is True, str(i.get("sonuc", ""))[:CEVAP_SINIRI]
            veren, saniye, token = s["veren"], round(time.time() - s["basladi"][ad], 2), 0
            if not tamam:
                s.setdefault("dusen", set()).add(ad)
                # Ikizi suruyorsa ya da devralacak biri varsa hata soran kisiye donmez.
                if s["yapanlar"] - {ad} or self.baskasi_var(ad, s):
                    s["basladi"].pop(ad)
                    self.cek(ad, s)
                    self.defter(uye=ad, veren=veren, tur=s["tur"], saniye=saniye, tamam=False, token=0)
                    return True
            import maas
            ai_isi = s["tur"] == "soru" and tamam
            token = maas.isle(VERI, ad, self.gorulen[ad]["cihaz"]["sistem"], veren, saniye, i.get("token"),
                              s["veri"] if ai_isi else None, sonuc, dus=veren in uyeler())   # ayrilan uyeye hesap acilmaz
            s.update(durum="bitti", sonuc={"tamam": tamam, "sonuc": sonuc, "yapan": ad, "model": self.gorulen[ad]["cihaz"]["model"], "token": token})
            self.bitenler[no] = set(s["basladi"])
            while len(self.bitenler) > 200: del self.bitenler[next(iter(self.bitenler))]
            self.defter(uye=ad, veren=veren, tur=s["tur"], saniye=saniye, tamam=tamam, token=token)
            self.kilit.notify_all()
        return True

    def is_ekle(self, veren, i):
        tur, veri = i.get("tur"), i.get("veri")
        if tur not in ("ozet", "soru") or not isinstance(veri, str) or not 0 < len(veri) <= SORU_SINIRI:
            raise Red(f"İş türü ozet ya da soru, en çok {SORU_SINIRI} harf olmalı.")
        with self.kilit:
            # Alinmayan isler birikmesin: bir saatten eski olan duser.
            for no in [n for n, s in self.isler.items() if s["eklendi"] < time.time() - 3600]: del self.isler[no]
            if veren and sum(s["veren"] == veren and s["durum"] != "bitti" for s in self.isler.values()) >= ACIK_IS:
                raise Red("Bekleyen işin çok; önce onlar bitsin.")
            if len(self.isler) >= 200: raise Red("Havuz dolu.")
            if tur == "soru":
                import maas
                try: veri = maas.soru_hazirla(VERI, veren, veri, i.get("beyin") is True)
                except ValueError as e: raise Red(str(e))
            no = secrets.token_hex(8)
            self.isler[no] = {"tur": tur, "veri": veri, "veren": veren, "durum": "bekliyor", "eklendi": time.time()}
            self.kilit.notify_all()
        return no

    def sonuc(self, veren, i):
        bitis = time.time() + BEKLE
        with self.kilit:
            while True:
                s = self.isler.get(i.get("no"))
                if not s or s["veren"] != veren: raise Red("böyle bir iş yok")
                if s["durum"] == "bitti": return self.isler.pop(i["no"])["sonuc"]
                if time.time() >= bitis: return None
                self.kilit.wait(bitis - time.time())

    def durum(self):
        an = time.time()
        with self.kilit:
            L = [{"ad": ad, "bagli": bool(g := self.gorulen.get(ad)) and an - g["an"] < CANLI, **(g["cihaz"] if g else {}),
                  "onayli": bool(g) and onayli(ad, g["cihaz"]["model"])}
                 for ad in uyeler()]
            return {"uyeler": L, "bekleyen": sum(s["durum"] != "bitti" for s in self.isler.values())}

    def islem(self, i):
        t = i.get("t")
        if t == "katil": return self.katil(i)
        ad = self.kim(i.get("kimlik"))
        if ad is None: raise Red("Üye değilsin.")
        if t in ("al", "ver", "birak") and ad: return getattr(self, t)(ad, i)
        if t == "is": return self.is_ekle(ad, i)
        if t == "sonuc": return self.sonuc(ad, i)
        if t == "durum": return self.durum()
        if t in ("beyin", "beyin_kur"):   # herkes yalniz kendi beynini gorur ve degistirir
            import maas
            with self.kilit:
                if t == "beyin_kur":
                    try: maas.kur(VERI, ad, i.get("yonerge"))
                    except ValueError as e: raise Red(str(e))
                h = maas.hesap(VERI, ad)
                return {k: h[k] for k in ("yonerge", "maas", "bakiye")}
        if t in ("oy", "secim"):
            import secim   # yalniz havuzu tutanda gerekir
            with self.kilit:
                if t == "oy":
                    try: secim.oy_ver(ozet(i["kimlik"]), i.get("yz"), i.get("evet"), VERI)
                    except ValueError as e: raise Red(str(e))
                return secim.sonuc(VERI)
        if t == "ayril" and ad:
            with self.kilit: self.birak_hepsi(ad)
            cikar(ad); return True
        raise Red("bozuk istek")

class Red(Exception):
    pass

class Istek(socketserver.BaseRequestHandler):
    def handle(self):
        if not self.server.yer.acquire(blocking=False): return
        try:
            self.request.settimeout(10)
            with self.server.tls.wrap_socket(self.request, server_side=True) as t:
                with t.makefile("rb") as f: satir = f.readline(SINIR + 1)
                if not satir.endswith(b"\n"): return
                try: c = {"sonuc": self.server.islem(json.loads(satir))}
                except Red as e: c = {"hata": str(e)}
                except (KeyError, TypeError, ValueError, AttributeError): c = {"hata": "bozuk istek"}
                t.sendall(json.dumps(c).encode() + b"\n")
        except (OSError, ValueError): pass
        finally: self.server.yer.release()

# ---------- katilan ----------

def katil(kod, ad):
    try: p = json.loads(base64.urlsafe_b64decode(kod + "=" * (-len(kod) % 4))); adres, parmak, sir = p["a"], p["p"], p["s"]
    except (ValueError, KeyError, TypeError): raise SystemExit("Davet kodu bozuk.")
    if (EV / "uye.json").exists(): raise SystemExit("Bu cihaz zaten üye. Önce: havuz.py ayril")
    kimlik = secrets.token_urlsafe(32)   # cihazda uretilir; havuz yalniz ozetini tutar
    sor_havuz(adres, parmak, {"t": "katil", "ad": ad, "davet": sir, "kimlik": kimlik})
    yaz_dosya(EV / "uye.json", {"ad": ad, "adres": adres, "parmak": parmak, "kimlik": kimlik})

def baglanti():
    """(adres, parmak, kimlik): uyelik varsa o, yoksa bu cihazdaki havuzun yoneticisi."""
    u = oku_json(EV / "uye.json", None)
    if u: return u["adres"], u["parmak"], u["kimlik"]
    if (VERI / "yonetici").exists(): return oku_json(VERI / "adres.json", ADRES), parmak_izi(), yonetici()
    raise SystemExit("Önce havuza katıl: havuz.py katil KOD AD")

def cagir(t, **k):
    adres, parmak, kimlik = baglanti()
    return sor_havuz(adres, parmak, {"t": t, "kimlik": kimlik, **k})

def sohbet_yz(model):
    """Sohbet uygulamasi modeli (yerel bir ara sunucu arkasinda olsa da) havuza giremez: kurallara aykiri."""
    return bool(re.search(r"(^|/)(claude|chatgpt|gemini|grok|gpt-(?!oss)|o[1345](?=$|[-:]))", str(model).lower()))

def yerel_istek(taban, yol, govde=None, sure=240):
    """Yapay zekaya istek. Yalniz bu cihazdaki adres; vekil sunucu ve yonlendirme izlenmez."""
    u = urlsplit(taban)
    if u.scheme != "http" or u.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("yapay zekâ adresi bu cihazda olmalı (127.0.0.1)")
    b = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=sure)
    try:
        b.request("POST" if govde else "GET", yol, json.dumps(govde) if govde else None, {"content-type": "application/json"})
        r = b.getresponse()
        if r.status != 200: raise OSError(f"yapay zekâ {r.status} döndü")
        return json.loads(r.read(1 << 22))
    finally: b.close()

def ai_bul(adres=None, model=None):
    """Bu cihazda calisan model: Ollama ya da OpenAI bicimli (LM Studio, llama.cpp). Bulut modelleri sayilmaz."""
    for taban in [adres] if adres else ["http://127.0.0.1:11434", "http://127.0.0.1:1234", "http://127.0.0.1:8080"]:
        for yol, liste, alan, bicim in (("/api/tags", "models", "name", "ollama"), ("/v1/models", "data", "id", "openai")):
            try:
                L = [m for m in yerel_istek(taban, yol, sure=3)[liste]
                     if not m.get("remote_host") and not re.search(r"[:-]cloud\b", m[alan]) and "embed" not in m[alan] and not sohbet_yz(m[alan])]
                adlar = [m[alan] for m in L]
            except (OSError, ValueError, KeyError, TypeError, AttributeError, http.client.HTTPException): continue
            if model: adlar = [a for a in adlar if a == model]
            if adlar: return {"adres": taban, "bicim": bicim, "model": adlar[0]}
    return None

def yap(tur, veri, ai):
    """Cihazda yapilan isler yalniz bunlar. (sonuc, modelin bildirdigi token) doner."""
    if tur == "ozet": return ozet(veri), 0
    if tur == "soru" and ai:
        if ai["bicim"] == "ollama":
            c = yerel_istek(ai["adres"], "/api/generate", {"model": ai["model"], "prompt": veri, "stream": False, "options": {"num_predict": 2048}})
            return c["response"], c.get("prompt_eval_count", 0) + c.get("eval_count", 0)
        c = yerel_istek(ai["adres"], "/v1/chat/completions", {"model": ai["model"], "max_tokens": 2048, "messages": [{"role": "user", "content": veri}]})
        return c["choices"][0]["message"]["content"], (c.get("usage") or {}).get("total_tokens", 0)
    raise ValueError("bu iş burada yapılmıyor")

def bir_is(ai, bekle=BEKLE):
    """Havuzdan bir is al, yap, sonucu ver. Is yoksa None."""
    cihaz = {"sistem": "Android" if "ANDROID_ROOT" in os.environ else platform.system(),
             "cekirdek": os.cpu_count() or 0, "model": ai["model"] if ai else ""}
    i = cagir("al", cihaz=cihaz, bekle=bekle)
    if not i: return None
    try: (sonuc, token), tamam = yap(i["tur"], i["veri"], ai), True
    except KeyboardInterrupt:
        try: cagir("birak", no=i["no"])   # cekilirken is bekletilmez, hemen baskasina gecer
        except OSError: pass
        raise
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, http.client.HTTPException) as e: sonuc, token, tamam = str(e), 0, False
    cagir("ver", no=i["no"], tamam=tamam, sonuc=str(sonuc)[:CEVAP_SINIRI], token=token)
    return i["tur"], tamam

def kat(adres=None, model=None):
    if not (EV / "uye.json").exists(): raise SystemExit("Önce havuza katıl: havuz.py katil KOD AD")
    ai = ai_bul(adres, model)
    if (adres or model) and not ai: raise SystemExit("Yapay zekâ bulunamadı. Açık mı, adı doğru mu?")
    print(f"Havuzdasın. Yapay zekâ: {ai['model'] if ai else 'yok (yalnız işlemci katılıyor)'}. Soru gelmesi için havuzu tutanın onayı gerekir. Çekmek için Ctrl+C.", flush=True)
    while True:
        try:
            r = bir_is(ai)
            if r: print(f"{time.strftime('%H:%M')} {temiz(r[0])}: {'yapıldı' if r[1] else 'yapılamadı'}", flush=True)
        except OSError as e:
            if "Üye değilsin" in str(e): raise SystemExit("Üyeliğin bitmiş.")
            print(f"Havuza ulaşılamıyor: {e}", flush=True); time.sleep(10)

def is_yaptir(tur, veri, sure=600, **ek):
    no = cagir("is", tur=tur, veri=veri, **ek)
    bitis = time.time() + sure
    while time.time() < bitis:
        r = cagir("sonuc", no=no)
        if r: return r
    raise OSError("işi alan olmadı")

def main(a):
    komut, ek = (a[0], a[1:]) if a else ("", [])
    try:
        if komut == "ac":
            adres = ek[0] if ek else oku_json(VERI / "adres.json", ADRES)
            with Havuz(adres) as h:
                yaz_dosya(VERI / "adres.json", json.dumps(adres))
                print(f"Havuz açık: {adres}", flush=True)
                h.serve_forever()
        elif komut == "davet":
            print(f"Davet kodu (24 saat, tek kişi):\n{davet(*ek[:1])}\nKatılan yazar: python3 havuz.py katil KOD AD")
        elif komut == "cikar" and ek: cikar(ek[0]); print(f"{temiz(ek[0])} çıkarıldı.")
        elif komut == "onayla" and len(ek) == 2: onayla(*ek); print(f"{temiz(ek[0])}: {temiz(ek[1])} onaylandı.")
        elif komut == "onay-kaldir" and len(ek) == 1: onayla(ek[0], None); print(f"{temiz(ek[0])}: onay kaldırıldı.")
        elif komut == "maas" and len(ek) in (1, 2) and ek[0].isdigit():
            import maas
            if ek[1:] and ek[1] not in uyeler(): raise SystemExit(f"{temiz(ek[1])} havuzda yok.")
            try: maas.ayarla(VERI, int(ek[0]), *ek[1:])
            except ValueError as e: raise SystemExit(str(e))
            print(f"{temiz(ek[1]) if ek[1:] else 'Herkes'}: günde {int(ek[0])} token.")
        elif komut == "katil" and len(ek) == 2:
            katil(*ek); print("Üye oldun. Cihazını vermek için: python3 havuz.py kat")
        elif komut == "kat":
            s = dict(zip(ek[::2], ek[1::2]))
            if len(ek) % 2 or set(s) - {"--ai", "--model"}: raise SystemExit(__doc__)
            kat(s.get("--ai"), s.get("--model"))
        elif komut == "ayril":
            try: cagir("ayril")
            except OSError as e: print(f"Havuza bildirilemedi: {e}")
            (EV / "uye.json").unlink(missing_ok=True); print("Ayrıldın.")
        elif komut == "beyin" and (not ek or ek == ["sil"] or (ek[0] == "kur" and len(ek) > 1)):
            h = cagir("beyin_kur", yonerge=" ".join(ek[1:])) if ek else cagir("beyin")
            print(temiz(f"Beyin: {h['yonerge'] or 'kurulu değil'}\nMaaş: günde {h['maas']} token\nBakiye: {h['bakiye']} token" if h["maas"] or h["bakiye"] else f"Beyin: {h['yonerge'] or 'kurulu değil'}\nMaaş: yok\nBakiye: düşülmez"))
        elif (komut == "sor" and ek) or (komut == "beyin" and ek[:1] == ["sor"] and len(ek) > 1):
            r = is_yaptir("soru", " ".join(ek[1:] if komut == "beyin" else ek), beyin=komut == "beyin")
            if not r["tamam"]: raise SystemExit(f"Yapılamadı: {temiz(r['sonuc'])}")
            print(f"{temiz(r['sonuc'])}\n\n— {temiz(r['yapan'])}, {temiz(r['model'])}, {temiz(r.get('token', 0))} token")
        elif komut == "secim" or (komut == "oy" and len(ek) == 2 and ek[1] in ("evet", "hayir", "hayır", "geri")):
            L = cagir("secim") if komut == "secim" else cagir("oy", yz=ek[0], evet={"evet": True, "geri": None}.get(ek[1], False))
            for s in L:
                print(temiz(f"{s['kimlik']}: {'ekli' if s['ekli'] else 'ekli değil'} (evet {s['evet']}, hayır {s['hayir']})"))
        elif komut == "durum":
            d = cagir("durum")
            for u in d["uyeler"]:
                print(temiz(f"{u['ad']}: {'bağlı' if u['bagli'] else 'bağlı değil'}" +
                            (f", {u['sistem']}, {u['cekirdek']} çekirdek, yapay zekâ: {u['model'] or 'yok'}" + (" (onaysız)" if u["model"] and not u["onayli"] else "") if "sistem" in u else "")))
            print(f"Bekleyen iş: {d['bekleyen']}")
        else: raise SystemExit(__doc__)
    except KeyboardInterrupt: print()
    except OSError as e: raise SystemExit(f"Olmadı: {e}")

if __name__ == "__main__":
    main(sys.argv[1:])
