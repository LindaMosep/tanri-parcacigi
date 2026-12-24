#!/usr/bin/env python3
"""Ağ yayını uçtan uca: geçici ev ve ağ, iki parçacık, yalnız 127.0.0.1."""
import base64, io, json, os, socket, sys, tempfile, threading, time
from pathlib import Path

T = tempfile.mkdtemp(prefix="canli-sina-")
os.environ.update(HOME=T, AG_VERI=T + "/veri")
KOK = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(KOK), os.environ.get("YAYIN_HATTI", str(KOK.parent / "yayin-aksam"))]
import ag, ag_hedef, bul, canli

def kapi():
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); return s.getsockname()[1]

for ad in ("yayinci", "izleyen"): ag.kur(ad, f"127.0.0.1:{kapi()}")
s = ag.Sunucu("yayinci"); threading.Thread(target=s.serve_forever, daemon=True).start()
sor = lambda v: ag.sor("izleyen", "yayinci", {"tur": "is", "is": "yayin-al", "veri": v})

assert sor(None) == {"yayin": False}
h = ag_hedef.AgHedef("ag", {}, lambda m: None)
h.ver(b"x" * 10); assert sor(None) == {"yayin": False}, "onaysız veri çıkmamalı"
h.ac(); veri = os.urandom(ag_hedef.PARCA * 3 + 100); h.ver(veri); h.t = 0; h.ver(b"")
alinan, no = b"", -1
while True:
    c = sor(no)
    if not c["veri"]: break
    alinan += base64.b64decode(c["veri"]); no = c["no"]
assert alinan == veri, "parçalar aynı baytları vermeli"
h.ver(os.urandom(ag_hedef.PARCA * 40))
assert len(list(canli.KLASOR.glob("*.ts"))) <= ag_hedef.SAKLA
assert sor(0)["no"] > 1, "geride kalan izleyici sona atlar"
def gorur(secim):
    """Seçimi yayın hattının yazdığı biçimde dosyaya koyar."""
    tur, _, hublar = secim.partition(" ")
    (canli.KLASOR / "gorunurluk.json").write_text(json.dumps({"tur": tur, "hublar": [x for x in hublar.split(",") if x]}))
    return sor(None)["yayin"]

assert not gorur("ozel"), "özel yayın üyeye çıkmamalı"
assert not gorur("hub aile"), "hubda olmayan göremez"
ag.main(["hub", "izleyen", "is,aile"])
assert gorur("hub aile") and not gorur("hub baska") and gorur("hub baska,is")
assert gorur("herkes")
(canli.KLASOR / "gorunurluk.json").write_text("bozuk"); assert not sor(None)["yayin"], "bozuk dosyada kimse görmez"
# yayılma: izleyen aktarır, üçüncü üye yayıncıya ulaşamazsa ondan alır; arama ikisini de bulur
gorur("herkes")
for ad in ("aktaran", "ucuncu"): ag.kur(ad, f"127.0.0.1:{kapi()}")
a = ag.Sunucu("aktaran"); threading.Thread(target=a.serve_forever, daemon=True).start()
(canli.KLASOR / "tanim.json").write_text(json.dumps({"kim": "yayinci", "baslik": "Akşam Işığı", "etiket": ["müzik"]}))
h.ac(); veri = os.urandom(ag_hedef.PARCA * 3); h.ver(veri)
gercek = canli.temizle; canli.temizle = lambda k: None   # aktaranın parçaları sınama için kalsın
def akit(ben):
    c = io.BytesIO(); t = threading.Thread(target=canli.izle, args=(ben, "yayinci", True, c), daemon=True); t.start()
    for _ in range(100):
        if len(c.getvalue()) >= len(veri): break
        time.sleep(.05)
    return c.getvalue()
assert akit("aktaran") == veri
r = bul.bul("ucuncu", "ışığı")
assert [(y["yayinci"], sorted(y["kaynak"])) for y in r["yayinlar"]] == [("yayinci", ["aktaran", "yayinci"])], r
assert bul.bul("ucuncu", "müzik")["yayinlar"] and not bul.bul("ucuncu", "yokboyle")["yayinlar"]
assert bul.bul("ucuncu", "aile")["hublar"][0]["uyeler"] == ["izleyen"]
s.shutdown(); s.server_close()
assert akit("ucuncu") == veri, "yayıncıya ulaşılamayınca aktarandan gelir"
assert [y["kaynak"] for y in bul.bul("izleyen")["yayinlar"]][0].count("aktaran") == 1
# aktaran izni uygular, bozulan parça kabul edilmez
aktar = lambda kim: ag.sor(kim, "aktaran", {"tur": "is", "is": "yayin-al", "veri": {"yayinci": "yayinci", "son": None}})
c = aktar("izleyen"); b = c["belge"]
assert canli.gecerli(b, ag.uyeler(), "yayinci")
assert not canli.gecerli({**b, "gorunurluk": {"tur": "herkes", "hublar": ["x"]}}, ag.uyeler(), "yayinci")
assert not canli.gecerli(b, ag.uyeler(), "aktaran")
k = canli.AKTARIM / "aktaran" / "yayinci"
for f in k.glob("*.ts"): f.write_bytes(b"sahte")
c = io.BytesIO(); canli.izle("ucuncu", "yayinci", False, c); assert c.getvalue() == b"", "sahte parça yazılmaz"
canli.sakla(k, canli.belge(ag.VERI, "yayinci", 99, b"y", time.time()), b"y")
(canli.KLASOR / "gorunurluk.json").write_text(json.dumps({"tur": "hub", "hublar": ["aile"]}))
canli.sakla(k, canli.belge(ag.VERI, "yayinci", 100, b"z", time.time()), b"z")
assert aktar("izleyen")["yayin"] and not aktar("ucuncu")["yayin"], "hubda olmayan aktarandan da alamaz"
assert not ag.sor("ucuncu", "aktaran", {"tur": "bul"})
gercek(k); assert not aktar("izleyen")["yayin"]
canli.temizle = gercek; a.shutdown()
s = ag.Sunucu("yayinci"); threading.Thread(target=s.serve_forever, daemon=True).start()

h.kapat(); assert sor(no) == {"yayin": False} and not list(canli.KLASOR.glob("*.ts"))
s.shutdown()
print("geçti")
