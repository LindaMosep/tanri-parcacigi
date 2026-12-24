#!/usr/bin/env python3
"""Uc parcacigi bu PC'de gecici klasorde kurar ve sinar. python3 -I sina.py"""
import hashlib, os, socket, sys, tempfile, threading
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ag

def bos():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]

def reddedildi(f):
    try: f()
    except OSError: return True
    return False

with tempfile.TemporaryDirectory() as k:
    ag.VERI = Path(k) / "bir"
    for ad in ("a", "b", "c"): ag.kur(ad, f"127.0.0.1:{bos()}")
    assert os.stat(ag.VERI / "anahtar/a/anahtar.pem").st_mode & 0o777 == 0o600
    sunucular = {ad: ag.Sunucu(ad) for ad in ("a", "b")}   # c kapali
    for s in sunucular.values(): threading.Thread(target=s.serve_forever, daemon=True).start()

    m = ag.matris("a")
    assert m["a"] == {"b": True, "c": False} and m["b"] == {"a": True, "c": False} and m["c"] is None, m
    assert ag.is_ver("a", "ozet", "kai") == {"yapan": "b", "sonuc": hashlib.sha256(b"kai").hexdigest()}
    assert ag.is_ver("c", "yanki", "çağrı") == {"yapan": "a", "sonuc": "çağrı"}
    assert reddedildi(lambda: ag.is_ver("a", "rm -rf", None))
    assert reddedildi(lambda: ag.sor("a", "b", {"tur": "is", "is": "kabuk"}))

    # Yabanci: kendi matrisini kurmus, b'nin adresini bilen biri.
    asil = ag.VERI
    b = ag.uyeler()["b"]
    ag.VERI = Path(k) / "yabanci"
    ag.kur("x", f"127.0.0.1:{bos()}")
    (ag.VERI / "matris/b.json").write_text(__import__("json").dumps(b))
    yabanci = ag.VERI
    # Sunucu asil matrisi, istemci kendi matrisini kullansin diye istegi ayri surecte yap.
    import subprocess
    ag.VERI = asil
    r = subprocess.run([sys.executable, "-I", str(Path(ag.__file__)), "is", "x", "yanki", "1"],
                       env={**os.environ, "AG_VERI": str(yabanci)}, capture_output=True, text=True, timeout=30)
    assert r.returncode != 0 and "yapan" not in r.stdout, r

    # Cikarilan parcacik artik is veremez.
    c_kimlik = (asil / "matris/c.json").read_text()
    assert ag.sor("c", "b", {"tur": "selam"}) == "b"
    (asil / "matris/c.json").rename(asil / "c.eski")
    eski = ag.uyeler
    ag.uyeler = lambda: {**eski(), "c": __import__("json").loads(c_kimlik)} if threading.current_thread() is threading.main_thread() else eski()
    assert reddedildi(lambda: ag.sor("c", "b", {"tur": "selam"}))
    ag.uyeler = eski

    # Imzalar: katilma matriste, isler defterde; surum yazili, ayni is tek satirda sayilir.
    import json
    (asil / "c.eski").rename(asil / "matris/c.json")
    ag.is_ver("a", "ozet", "bir"); ag.is_ver("a", "ozet", "iki")
    L = ag.agdan_imzalar("a", ag.matris("a"))
    assert [k["tur"] for k in L["c"]] == ["katıldı"], L["c"]
    ozet = [k for k in L["b"] if k["tur"] == "ozet"]
    assert len(ozet) == 1 and ozet[0]["adet"] == 3 and ozet[0]["surum"] == ag.SURUM, ozet
    assert "b buradaydı: ozet, sürüm 1.1" in ag.okunur(ozet[0])
    assert ag.imzalar("b", [{**ozet[0], "adet": 99}, {**ozet[0], "kim": "a"}, "bozuk"]) == [ag.uyeler()["b"]["imza"]]
    for i in range(30): ag.isle("b", f"t{i}")
    assert len(ag.defter("b")) == ag.IMZA_SINIRI and ag.defter("b")[0]["tur"] == "t29"
    import goruntu
    s = goruntu.sayfa(ag.matris("a"), "a", imza=L)
    assert "b buradayd" in s and ozet[0]["imza"] not in s

    for s in sunucular.values(): s.shutdown(); s.server_close()
# Tasarim arsivi: eski surum kalir, silinen dosya kalir, agdan alinir.
import base64, subprocess, tasarim
with tempfile.TemporaryDirectory() as k:
    p = Path(k) / "projeler"; (p / "x/veri").mkdir(parents=True)
    tasarim.DEPO = Path(k) / "depo"; ag.VERI = Path(k) / "ag"
    def g(*a): subprocess.run(["git", "-C", str(p / "x"), "-c", "user.name=s", "-c", "user.email=s@s", *a], check=True, capture_output=True)
    g("init"); (p / "x/a.css").write_text("bir"); g("add", "a.css"); g("commit", "-m", "1")
    (p / "x/a.css").write_text("iki"); g("commit", "-am", "2")
    (p / "x/veri/ozel.html").write_text("girmez"); (p / "x/kod.py").write_text("girmez")
    assert tasarim.topla(p)[1] == []
    (p / "x/a.css").unlink(); assert tasarim.topla(p) == (0, [])
    for ad in ("a", "b"): ag.kur(ad, f"127.0.0.1:{bos()}")
    s = ag.Sunucu("b"); threading.Thread(target=s.serve_forever, daemon=True).start()
    L = ag.is_ver("a", "tasarim-liste")["sonuc"]["kayit"]
    al = lambda sha: base64.b64decode(ag.is_ver("a", "tasarim-al", {"sha": sha})["sonuc"]["veri"])
    assert sorted(al(x[2]) for x in L) == [b"bir", b"iki"], L
    assert reddedildi(lambda: al("../kayit.jsonl"))
    s.shutdown(); s.server_close()
# Is gecmisi: dallar ve eski haller agdan okunur; silinen dal kayitta kalir.
import gecmis
with tempfile.TemporaryDirectory() as k:
    p = Path(k) / "projeler"; (p / "x").mkdir(parents=True); (p / "y").mkdir()
    gecmis.DEPO = Path(k) / "depo"; ag.VERI = Path(k) / "ag"
    def g(*a): subprocess.run(["git", "-C", str(p / "x"), "-c", "user.name=s", "-c", "user.email=s@s", *a], check=True, capture_output=True)
    g("init", "-b", "ana"); (p / "x/ş.txt").write_text("bir"); g("add", "."); g("commit", "-m", "ilk")
    g("checkout", "-b", "yan"); (p / "x/b.txt").write_text("iki"); g("add", "."); g("commit", "-m", "yan iş"); g("checkout", "ana")
    assert gecmis.topla(p)[1] == [] and gecmis.topla(p) == (0, [])
    g("branch", "-D", "yan"); assert gecmis.topla(p) == (1, [])
    for ad in ("a", "b"): ag.kur(ad, f"127.0.0.1:{bos()}")
    s = ag.Sunucu("b"); threading.Thread(target=s.serve_forever, daemon=True).start()
    L = ag.is_ver("a", "gecmis-liste")["sonuc"]["x"]
    assert L["commit"] == 2 and L["dallar"]["refs/heads/yan"] is None, L
    al = lambda i: ag.is_ver("a", "gecmis-al", i)["sonuc"]["kayit"]
    assert sorted(c["baslik"] for c in al("x")) == ["ilk", "yan iş"]
    assert [(c["baslik"], c["dosyalar"]) for c in al({"proje": "x", "dal": "ana"})] == [("ilk", ["ş.txt"])]
    assert reddedildi(lambda: al("y"))
    assert "Git'i olmayan" in (gecmis.DEPO / "liste.html").read_text()
    s.shutdown(); s.server_close()
# Kai Code modulleri: agdan okunur, tasarim baglari gorunur, liste disi dosya verilmez.
import kod
with tempfile.TemporaryDirectory() as k:
    ag.VERI = Path(k) / "ag"
    for ad in ("a", "b"): ag.kur(ad, f"127.0.0.1:{bos()}")
    s = ag.Sunucu("b"); threading.Thread(target=s.serve_forever, daemon=True).start()
    L = {m["yol"]: m for m in ag.is_ver("a", "kod-liste")["sonuc"]}
    assert len(L) == len(kod.yollar()), L
    assert "kai-code/gorunum.py" in L["kai-code/kai_code.py"]["kullanir"]
    assert {"kai-code/web.css", "kai-code/web.js", "yazi-kurali/Lexend.ttf"} <= {y for m in L.values() for y in m["kullanir"]}
    assert "def iste" in ag.is_ver("a", "kod-al", "kai-code/ortak.py")["sonuc"]
    assert reddedildi(lambda: ag.is_ver("a", "kod-al", "kai-birlesim/veri/merkez/belirtec"))
    s.shutdown(); s.server_close()
# Derleme: sohbet ve sorular agdan alinir; deneme ve baska kisi girmez.
import derle
with tempfile.TemporaryDirectory() as k:
    ag.VERI, derle.KAYNAK, derle.DEPO = Path(k) / "ag", Path(k) / "kaynak", Path(k) / "depo"
    (derle.KAYNAK / "merkez").mkdir(parents=True)
    def d(yol, *L): (derle.KAYNAK / yol).write_text("".join(json.dumps(x) + "\n" for x in L) + "yarım")
    h = lambda no, m, **e: {"olay": "ham", "no": no, "ham": m, "soyleyen": "sahip", "yazan": "girdi", "t": no, **e}
    d("defter.jsonl", h("1", "şarkı nerede"), h("2", "deneme sözü", soyleyen="deneme"), h("3", "yabancı", yazan="baska-kisi"))
    d("merkez/cevap.jsonl", {"t": "4", "tur": "cevap", "metin": "telefonda", "kisi": "sahip", "soz_no": "1"},
      {"t": "5", "tur": "sohbet", "metin": "deneme cevabı", "kisi": "deneme", "soz_no": "2"})
    d("merkez/kuyruk.jsonl", {"olay": "is", "is": "1", "tur": "soru", "soz_no": "1", "durum": "sirada", "t": "1"},
      {"olay": "durum", "is": "2", "durum": "soru", "metin": "Sileyim mi?", "t": "6"},
      {"olay": "durum", "is": "2", "durum": "cevaplandi", "metin": "hayır", "t": "7"},
      {"olay": "durum", "is": "3", "durum": "soru", "metin": "Açayım mı?", "t": "8"})
    for ad in ("a", "b"): ag.kur(ad, f"127.0.0.1:{bos()}")
    s = ag.Sunucu("b"); threading.Thread(target=s.serve_forever, daemon=True).start()
    al = lambda tur, i=None: ag.is_ver("a", tur, i)["sonuc"]
    assert [x["metin"] for x in al("sohbet-derle")["kayit"]] == ["şarkı nerede", "telefonda"]
    assert [(x["soran"], x["cevap"]) for x in al("soru-derle")["kayit"]] == [("sahip", "telefonda"), ("Kai", "hayır"), ("Kai", None)]
    assert al("soru-derle", "Sileyim")["toplam"] == 1 and al("sohbet-derle", {"gun": "2000"})["toplam"] == 0
    derle.PARCA = 1
    ilk = al("sohbet-derle")
    assert len(ilk["kayit"]) == 1 and ilk["sonraki"] == 1 and al("sohbet-derle", {"bas": 1})["sonraki"] is None
    assert derle.yaz() == (2, 3) and (derle.DEPO / "sorular.md").stat().st_mode & 0o77 == 0
    s.shutdown(); s.server_close()
print("Hepsi geçti.")
