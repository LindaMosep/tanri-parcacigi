#!/usr/bin/env python3
"""Havuz sinamasi: ayri sureclerde iki komsu, sifreli baglanti, gercek ekran karti (varsa)."""
import os, socket, subprocess, sys, tempfile, time
from pathlib import Path

KOK = Path(__file__).resolve().parent
gecici = tempfile.TemporaryDirectory()
os.environ["AG_VERI"] = gecici.name
sys.path.insert(0, str(KOK))
import ag, kaynak

def kapi():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]

def pay(ad, **k):
    kaynak.main(["ver", ad] + [f"{a}={b}" for a, b in k.items()])

for ad in ("ciz", "komsu", "diger"): ag.kur(ad, f"127.0.0.1:{kapi()}")
try: kaynak.Cuda(); kart = True
except OSError: kart = False
pay("ciz", vram=1 if kart else 0, ram=1, disk=1)
pay("komsu", ram=2, disk=2)
surecler = [subprocess.Popen([sys.executable, "-I", str(KOK / "ag.py"), "ac", a], env={**os.environ}) for a in ("komsu", "diger")]
try:
    for _ in range(50):
        if ag.ulasir("ciz", "komsu") and ag.ulasir("ciz", "diger"): break
        time.sleep(0.1)
    h = kaynak.Kaynak(ag.VERI, "ciz")
    a, b, c = os.urandom(kaynak.MB), os.urandom(kaynak.MB), os.urandom(3 * kaynak.MB)
    en = "vram" if kart else "ram"

    h.koy("a", a, en)
    assert h.nerede("a") == {("ciz", en): 2}, h.nerede("a")
    h.koy("b", b, en)                      # kendi ust katmani dolu: bir alta iner
    assert set(h.nerede("b")) == {("ciz", "ram" if kart else "disk")}, h.nerede("b")

    if kart:
        adres = h.ciz("b")                 # b cizilecek: ekran kartina cikar, a asagi iner
        assert len(adres) == 2 and h.nerede("b") == {("ciz", "vram"): 2}, h.nerede("b")
        assert ("ciz", "vram") not in h.nerede("a")
        assert b"".join(h.kendi.cuda.al(t) for t in adres) == b   # veri gercekten kartta
    assert h.al("a") == a and h.al("b") == b

    h.koy("c", c, "ram")                   # kendine sigmaz: komsunun payi da kullanilir
    assert any(y == "komsu" for y, _ in h.nerede("c")), h.nerede("c")
    assert h.al("c") == c
    assert h.ciz("c") is None and h.al("c") == c     # karta sigmayan nesne kaybolmaz

    onceki = dict(h.nesneler)
    try: h.koy("dev", os.urandom(20 * kaynak.MB)); raise AssertionError("sığmamalıydı")
    except MemoryError: pass
    assert list(h.nesneler) == list(onceki) and h.al("c") == c

    # pay vermeyen cihaza konmaz; baskasinin blogu okunmaz ve silinmez
    kimlik = next(x["kimlik"] for x in h.nesneler["c"] if x["yer"] == "komsu")
    sor = lambda kim, hedef, **k: ag.sor(kim, hedef, {"tur": "kaynak", **k})
    assert sor("ciz", "diger", ne="koy", kimlik="0" * 32, katman="ram", veri="eHg=") is False
    for istek in ({"ne": "al"}, {"ne": "al", "sahip": "ciz"}):
        try: sor("diger", "komsu", kimlik=kimlik, **istek); raise AssertionError("okumamalıydı")
        except OSError: pass
    assert sor("diger", "komsu", ne="sil", kimlik=kimlik) is False and h.al("c") == c

    for isim in list(h.nesneler): h.sil(isim)
    assert all(v["dolu"] == 0 for v in sor("ciz", "komsu", ne="durum").values())
    assert all(v == 0 for v in h.kendi.dolu.values())

    surecler[0].terminate(); surecler[0].wait()
    try: h.koy("c", c); raise AssertionError("komşu kapalıyken sığmamalıydı")
    except MemoryError: pass
    print("kaynak: hepsi geçti" + ("" if kart else " (ekran kartı yok, VRAM denenmedi)"))
finally:
    for s in surecler: s.terminate()
