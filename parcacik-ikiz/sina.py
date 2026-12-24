#!/usr/bin/env python3
"""Ikiz, isinlanma ve bostaki parcacik sinamasi; gecici klasorde. python3 -I sina.py"""
import json, socket, sys, tempfile, threading, time
from pathlib import Path
BURA = Path(__file__).resolve().parent
sys.path[:0] = [str(BURA), str(BURA.parent / "parcacik-agi")]
import havuz, ikiz

assert havuz.sec is ikiz.sec, "havuz ikiz modülünü kullanmıyor"

# yaris: en az yuklu ikili secilir; ikisi de duserse siradakine gecer.
denenen = []
def gonder(ad):
    denenen.append(ad)
    if ad in ("a", "b"): raise OSError("kapalı")
    return ad.upper()
assert ikiz.yaris(["c", "a", "b"], {"a": 0, "b": 0, "c": 5}.get, gonder) == ("c", "C")
assert set(denenen) == {"a", "b", "c"}
try: ikiz.yaris(["a"], lambda ad: 0, gonder)
except OSError as e: assert "kapalı" in str(e)
else: raise AssertionError("hata bekleniyordu")

with tempfile.TemporaryDirectory() as k:
    k = Path(k)
    havuz.VERI = k / "havuz"
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); adres = f"127.0.0.1:{s.getsockname()[1]}"
    h = havuz.Havuz(adres)
    havuz.yaz_dosya(havuz.VERI / "adres.json", json.dumps(adres))
    threading.Thread(target=h.serve_forever, daemon=True).start()
    def olarak(ad): havuz.EV = k / ad
    for ad in ("ali", "veli", "can"): olarak(ad); havuz.katil(havuz.davet(), ad)
    def al(ad): olarak(ad); return havuz.cagir("al", bekle=0)
    def ver(ad, no, tamam=True, sonuc="s"): olarak(ad); return havuz.cagir("ver", no=no, tamam=tamam, sonuc=sonuc)
    def sor(veri="a"): olarak("sahip"); return havuz.cagir("is", tur="ozet", veri=veri)
    def cevap(no): olarak("sahip"); return havuz.cagir("sonuc", no=no)

    # Ikiz: bostaki ikinci uye ayni isi alir, ucuncu almaz. Ilk cevap gecer, gec kalan hata almaz.
    no = sor()
    assert al("ali")["no"] == no and al("veli")["no"] == no and al("can") is None
    assert ver("veli", no, sonuc="ilk") and ver("ali", no, sonuc="gec")
    assert cevap(no)["sonuc"] == "ilk" and ver("ali", no)

    # Sahipsiz is, ikizlikten once gelir.
    bir, iki = sor("1"), sor("2")
    assert al("ali")["no"] == bir and al("veli")["no"] == iki and al("can")["no"] == bir
    h.isler.clear()

    # Isinlanma: birakilan is hemen baskasina gecer.
    no = sor(); assert al("ali")["no"] == no
    olarak("ali"); havuz.cagir("birak", no=no)
    assert h.isler[no]["durum"] == "bekliyor" and al("veli")["no"] == no
    h.isler.clear()

    # Isinlanma: yapamayan uyenin isi baskasina gecer; ona bir daha verilmez.
    no = sor(); assert al("ali")["no"] == no
    assert ver("ali", no, tamam=False) and h.isler[no]["durum"] == "bekliyor"
    assert al("ali") is None and al("veli")["no"] == no and ver("veli", no)
    assert cevap(no)["yapan"] == "veli"

    # Devralacak kimse yoksa hata soran kisiye doner.
    h.gorulen.clear(); no = sor(); assert al("ali")["no"] == no and ver("ali", no, tamam=False)
    assert cevap(no)["tamam"] is False

    # Bekleyen bostaki uye, is baskasina verilir verilmez ikiz olur (bekleme suresi dolmadan).
    alinan = {}
    def bekle(ad):
        u = json.loads((k / ad / "uye.json").read_text())
        alinan[ad] = havuz.sor_havuz(adres, u["parmak"], {"t": "al", "kimlik": u["kimlik"], "bekle": 10})
    T = [threading.Thread(target=bekle, args=(ad,)) for ad in ("ali", "veli")]
    for t in T: t.start()
    time.sleep(0.3); bas = time.time(); no = sor()
    for t in T: t.join()
    assert alinan["ali"]["no"] == alinan["veli"]["no"] == no and time.time() - bas < 3
    h.shutdown(); h.server_close()

    # Ag: iki parcacik acikken is ikisine birden gider.
    import ag
    ag.VERI = k / "ag"
    kapilar = []
    for ad in ("pc", "goz", "kulak"):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0)); ag.kur(ad, f"127.0.0.1:{s.getsockname()[1]}")
    acik = [ag.Sunucu(ad) for ad in ("goz", "kulak")]
    for s in acik: threading.Thread(target=s.serve_forever, daemon=True).start()
    assert ag.is_ver("pc", "yanki", "x")["sonuc"] == "x"
    bitis = time.time() + 5
    while time.time() < bitis and not all(ag.defter(a) for a in ("goz", "kulak")): time.sleep(0.05)
    assert all(ag.defter(a) for a in ("goz", "kulak")), "ikiz çalışmadı"
    acik[0].shutdown(); acik[0].server_close()
    assert ag.is_ver("pc", "yanki", "y") == {"yapan": "kulak", "sonuc": "y"}
    acik[1].shutdown(); acik[1].server_close()
print("İkiz sınaması geçti.")
