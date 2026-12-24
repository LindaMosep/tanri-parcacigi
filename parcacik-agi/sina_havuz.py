#!/usr/bin/env python3
"""Havuzu bu PC'de gecici klasorde sinar; yapay zeka sahtedir. python3 -I sina_havuz.py"""
import hashlib, json, os, shutil, socket, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import havuz

class SahteAI(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def cevap(self, d):
        s = json.dumps(d).encode()
        self.send_response(200); self.send_header("content-length", str(len(s))); self.end_headers(); self.wfile.write(s)
    def do_GET(self):
        if self.path != "/api/tags": return self.send_error(404)
        self.cevap({"models": [{"name": "buyuk:cloud"}, {"name": "uzak", "remote_host": "x"}, {"name": "kucuk:1b"}]})
    def do_POST(self):
        i = json.loads(self.rfile.read(int(self.headers["content-length"])))
        self.cevap({"response": f"{i['model']}: {i['prompt']}\x1b[2J"})

def reddedildi(f, soz=""):
    try: f()
    except (OSError, SystemExit, ValueError) as e: return soz in str(e)
    return False

with tempfile.TemporaryDirectory() as k:
    k = Path(k)
    havuz.VERI, bos = k / "havuz", k / "yonetici-ev"
    ai_s = ThreadingHTTPServer(("127.0.0.1", 0), SahteAI)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); adres = f"127.0.0.1:{s.getsockname()[1]}"
    h = havuz.Havuz(adres)
    havuz.yaz_dosya(havuz.VERI / "adres.json", json.dumps(adres))
    for s in (ai_s, h): threading.Thread(target=s.serve_forever, daemon=True).start()
    def olarak(ev): havuz.EV = ev

    # Katilma: kod tek kisilik, ad tek, kimlik havuzda yalniz ozet olarak durur.
    olarak(k / "ali"); kod = havuz.davet(); havuz.katil(kod, "ali")
    u = json.loads((havuz.EV / "uye.json").read_text())
    assert os.stat(havuz.EV / "uye.json").st_mode & 0o777 == 0o600
    assert u["kimlik"] not in (havuz.VERI / "uye/ali.json").read_text()
    olarak(k / "veli"); assert reddedildi(lambda: havuz.katil(kod, "veli"), "Davet kodu")
    ikinci = havuz.davet()
    assert reddedildi(lambda: havuz.katil(ikinci, "ali"), "alınmış")
    assert reddedildi(lambda: havuz.katil(ikinci, "../x"), "Ad:")
    havuz.katil(ikinci, "veli")

    # Secim: en iyiler ekli gelir; tek kisi degistiremez, iki ayni oy degistirir, cikan uyenin oyu duser.
    def secim_oy(kim, yz, evet):
        olarak(k / kim)
        return {s["kimlik"] for s in havuz.cagir("oy", yz=yz, evet=evet) if s["ekli"]}
    ilk = {"claude", "chatgpt", "gemini"}
    assert secim_oy("ali", "grok", True) == ilk
    assert secim_oy("ali", "grok", True) == ilk              # ayni kisi iki oy sayilmaz
    assert secim_oy("ali", "gemini", False) == ilk
    assert secim_oy("veli", "grok", True) == ilk | {"grok"}
    assert secim_oy("veli", "gemini", False) == (ilk | {"grok"}) - {"gemini"}
    assert secim_oy("veli", "gemini", None) == ilk | {"grok"}
    assert secim_oy(bos.name, "grok", False) == ilk | {"grok"}   # havuzu tutanin oyu da tek oy
    assert reddedildi(lambda: secim_oy("ali", "../x", True), "küçük harf")
    assert reddedildi(lambda: secim_oy("ali", "grok", "evet"), "Oy evet")
    olarak(k / "veli"); havuz.cikar("veli")
    olarak(k / "ali"); assert "grok" not in {s["kimlik"] for s in havuz.cagir("secim") if s["ekli"]}
    (k / "veli" / "uye.json").unlink(); olarak(k / "veli"); havuz.katil(havuz.davet(), "veli")

    # Suresi dolan davet gecmez.
    olarak(k / "gec"); eski = havuz.davet()
    for y in (havuz.VERI / "davet").glob("*.json"): y.write_text('{"son": 0}')
    assert reddedildi(lambda: havuz.katil(eski, "gec"), "Davet kodu")

    # Yanlis havuz: parmak izi tutmazsa kimlik gonderilmez. Uye olmayan is veremez.
    assert reddedildi(lambda: havuz.sor_havuz(adres, "0" * 64, {"t": "durum"}), "bu havuz değil")
    assert reddedildi(lambda: havuz.sor_havuz(adres, u["parmak"], {"t": "durum", "kimlik": "x" * 40}), "Üye değilsin")

    # Yapay zeka: yalniz yerel model; bulut ve uzak modeller sayilmaz, uzak adres reddedilir.
    ai = havuz.ai_bul(f"http://127.0.0.1:{ai_s.server_address[1]}")
    assert ai["model"] == "kucuk:1b", ai
    assert havuz.ai_bul("http://192.0.2.1:11434") is None

    # Is akisi: havuzu tutan sorar, veli (yapay zekasi yok) soruyu alamaz, ali yapar.
    olarak(bos); no = havuz.cagir("is", tur="soru", veri="merhaba")
    olarak(k / "veli"); assert havuz.bir_is(None, 0) is None
    assert reddedildi(lambda: havuz.cagir("sonuc", no=no), "böyle bir iş yok")   # baskasinin sonucu okunmaz
    assert reddedildi(lambda: havuz.cagir("ver", no=no, tamam=True, sonuc="sahte"), "sende değil")
    # Onaysiz ya da onaylanandan baska yapay zeka soru alamaz; onay agdan verilemez.
    olarak(k / "ali"); assert havuz.bir_is(ai, 0) is None
    assert reddedildi(lambda: havuz.cagir("onayla", ad="ali", model="kucuk:1b"), "bozuk istek")
    havuz.onayla("ali", "baska:7b"); assert havuz.bir_is(ai, 0) is None
    # Is alindiktan sonra onay kalkarsa cevap kabul edilmez.
    havuz.onayla("ali", "kucuk:1b")
    alinan = havuz.cagir("al", cihaz={"model": "kucuk:1b"}, bekle=0)
    havuz.onayla("ali", None)
    assert reddedildi(lambda: havuz.cagir("ver", no=alinan["no"], tamam=True, sonuc="x"), "onaylı değil")
    havuz.onayla("ali", "kucuk:1b"); assert havuz.bir_is(ai, 0) == ("soru", True)
    olarak(bos); r = havuz.cagir("sonuc", no=no)
    assert r["yapan"] == "ali" and r["sonuc"].startswith("kucuk:1b: merhaba") and "\x1b" not in havuz.temiz(r["sonuc"]), r

    # Uye de sorabilir; kendi sorusunu kendisi almaz; sinir asilmaz.
    olarak(k / "veli"); no = havuz.cagir("is", tur="ozet", veri="kai")
    assert havuz.bir_is(None, 0) is None
    olarak(k / "ali"); assert havuz.bir_is(None, 0) == ("ozet", True)
    olarak(k / "veli"); assert havuz.cagir("sonuc", no=no)["sonuc"] == hashlib.sha256(b"kai").hexdigest()
    for _ in range(havuz.ACIK_IS): havuz.cagir("is", tur="soru", veri="x")
    assert reddedildi(lambda: havuz.cagir("is", tur="soru", veri="x"), "çok")
    assert reddedildi(lambda: havuz.cagir("is", tur="kabuk", veri="rm -rf /"), "İş türü")

    # Donmeyen uyenin isi baskasina gider.
    h.isler.clear(); havuz.IS_SURESI = 0
    olarak(bos); no = havuz.cagir("is", tur="ozet", veri="a")
    olarak(k / "veli"); assert havuz.cagir("al", bekle=0)["no"] == no
    time.sleep(0.01)
    olarak(k / "ali"); assert havuz.bir_is(None, 0) == ("ozet", True)

    # Beyin ve maas: herkes kendi beynini kurar, sorusu havuzda yanitlanir, token bakiyesinden duser.
    import maas
    h.isler.clear(); havuz.IS_SURESI = 300
    olarak(k / "veli"); assert reddedildi(lambda: havuz.cagir("is", tur="soru", veri="s", beyin=True), "kurulu değil")
    b = havuz.cagir("beyin_kur", yonerge="Kısa yaz."); assert b["maas"] == maas.MAAS and b["yonerge"] == "Kısa yaz."
    once = b["bakiye"]
    assert reddedildi(lambda: havuz.cagir("beyin_kur", yonerge="x" * 2001), "en çok")
    no = havuz.cagir("is", tur="soru", veri="naber", beyin=True)
    olarak(k / "ali"); assert havuz.cagir("beyin")["yonerge"] == ""            # baskasinin beyni okunmaz
    assert havuz.bir_is(ai, 0) == ("soru", True)
    olarak(k / "veli"); r = havuz.cagir("sonuc", no=no)
    assert r["sonuc"].startswith("kucuk:1b: Kısa yaz.\n\nnaber") and r["token"] > 0
    assert havuz.cagir("beyin")["bakiye"] == once - r["token"]
    assert maas.isle(havuz.VERI, "ali", "pc", "", 1, 10**12, "ab", "cd") == 260   # sisirilen sayi metni asamaz
    assert maas.ozet(havuz.VERI)["tutuyor"]
    maas.ayarla(havuz.VERI, 5, "veli"); kalan = havuz.cagir("beyin")["bakiye"]
    assert maas.isle(havuz.VERI, "ali", "pc", "veli", 1, kalan + 7, "x" * 20000) == kalan + 7   # asan harcama kaybolmaz: borc
    assert reddedildi(lambda: havuz.cagir("is", tur="soru", veri="s"), "bakiyesi bitti")
    assert havuz.cagir("beyin_kur", yonerge="")["bakiye"] == -7                # silip kurmak maas vermez
    havuz.cagir("beyin_kur", yonerge="y")
    gun = maas.bugun; maas.bugun = lambda: gun() + 2
    once = maas.ozet(havuz.VERI)
    assert havuz.cagir("beyin")["bakiye"] == 3 and havuz.cagir("beyin")["bakiye"] == 3   # 2 gun x 5, 7 borc
    sonra = maas.ozet(havuz.VERI)
    assert sonra["geri"] == once["geri"] - 10 and sonra["basilan"] == once["basilan"] and sonra["tutuyor"]   # maas geri donusumden
    assert {x["ad"]: x["bakiye"] for x in maas.liste(havuz.VERI)}["veli"] == 3
    maas.bugun = gun
    t = maas.toplam(maas.olaylar(havuz.VERI))
    assert t["harcama"]["veli"] == sum(o["miktar"] for o in maas.olaylar(havuz.VERI) if o.get("isteyen") == "veli") > 0
    # Yarim yazilan son satir sayilmaz, sonraki yazim onu temizler.
    with open(havuz.VERI / "token.jsonl", "a") as f: f.write('{"tur": "is", "mik')
    assert maas.toplam(maas.olaylar(havuz.VERI)) == t
    maas.isle(havuz.VERI, "ali", "pc", "veli", 1)
    assert maas.ozet(havuz.VERI)["tutuyor"] and maas.olaylar(havuz.VERI)[-1]["miktar"] == 0

    d = havuz.cagir("durum")
    assert {x["ad"] for x in d["uyeler"] if x["bagli"]} == {"ali", "veli"}, d
    defter = (havuz.VERI / "defter.jsonl").read_text()
    assert '"uye": "ali"' in defter and "merhaba" not in defter

    # Cikarilan uye is alamaz.
    once, kalan = maas.ozet(havuz.VERI), maas.toplam(maas.olaylar(havuz.VERI))["bakiye"]["veli"]
    havuz.cikar("veli"); olarak(k / "veli")
    sonra = maas.ozet(havuz.VERI)
    assert sonra["geri"] == once["geri"] + kalan and sonra["tutuyor"]   # ayrilanin tokeni geri doner
    assert not (havuz.VERI / "beyin/veli.json").exists()
    assert reddedildi(lambda: havuz.bir_is(None, 0), "Üye değilsin")

    # Indiren kisi: dosya tek basina baska klasorde, ek paket olmadan calisir.
    olarak(bos); kod = havuz.davet()
    (k / "indiren").mkdir(); shutil.copy(havuz.__file__, k / "indiren/havuz.py")
    ortam = {**os.environ, "HAVUZ_EV": str(k / "yeni"), "HAVUZ_VERI": str(k / "indiren/veri")}
    def calistir(*a): return subprocess.run([sys.executable, "-I", "-S", str(k / "indiren/havuz.py"), *a], env=ortam, capture_output=True, text=True, timeout=60)
    r = calistir("katil", kod, "yeni"); assert r.returncode == 0, r.stderr
    havuz.onayla("yeni", "kucuk:1b")
    p = subprocess.Popen([sys.executable, "-I", "-S", str(k / "indiren/havuz.py"), "kat", "--ai", ai["adres"]], env=ortam, stdout=subprocess.PIPE, text=True)
    try:
        assert "kucuk:1b" in p.stdout.readline()
        r = subprocess.run([sys.executable, "-I", str(Path(havuz.__file__)), "sor", "selam"],
                           env={**os.environ, "HAVUZ_EV": str(bos), "HAVUZ_VERI": str(havuz.VERI)}, capture_output=True, text=True, timeout=60)
        assert r.returncode == 0 and "kucuk:1b: selam" in r.stdout and "yeni" in r.stdout, r
    finally:
        p.terminate(); p.wait()
    r = calistir("ayril"); assert r.returncode == 0 and "yeni" not in havuz.uyeler(), r
    h.shutdown(); ai_s.shutdown()
print("Havuz sınaması geçti.")
