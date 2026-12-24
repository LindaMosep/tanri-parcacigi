#!/usr/bin/env python3
"""python3 -I sina_benzer.py : gecici bir agda benzer kisi aramasini sinar."""
import os, sys, tempfile, threading
from pathlib import Path

gecici = tempfile.TemporaryDirectory()
os.environ["AG_VERI"] = gecici.name
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ag, benzer, kisilik
kisilik.DEPO = Path(gecici.name) / "matris/kisilik"

def beyin(ad, *sozler):
    for e in sozler: kisilik.ekle(ad, "zevk", e)
    kisilik.ac(ad, "zevk")

sunucular = []
for i, ad in enumerate(("ben", "yakin", "uzak", "kapali")):
    ag.kur(ad, f"127.0.0.1:{8961 + i}")
    s = ag.Sunucu(ad); sunucular.append(s)
    threading.Thread(target=s.serve_forever, daemon=True).start()

try: benzer.ara(ag, "ben"); raise AssertionError("kartsız arama geçti")
except ValueError: pass
beyin("ben", "İmge", "müzik", "sistem"); benzer.ac(ag.VERI, "ben", {})
assert benzer.ara(ag, "ben") == []                       # kimse kart açmadı
beyin("yakin", "imge", "Müzik", "oyun"); benzer.ac(ag.VERI, "yakin", {"hub": ["ses motoru"]})
beyin("uzak", "müzik", "spor"); benzer.ac(ag.VERI, "uzak", {"hub": ["ses motoru"]})

L = benzer.ara(ag, "ben")
assert [b["kim"] for b in L] == ["yakin"], L             # tek ortak soz yetmez, kapali gorunmez
assert L[0]["puan"] == 50 and L[0]["ortak"] == ["imge", "müzik"] and "beyin" not in L[0]
assert benzer.ara(ag, "ben", "hub", "ses") == L
assert benzer.ara(ag, "ben", "yayin") == [] and benzer.ara(ag, "ben", "hub", "yok") == []
kisilik.ac("yakin", "zevk", False)                     # bolum kapaninca eslesme de biter
assert benzer.ara(ag, "ben") == []
kisilik.ac("yakin", "zevk")
benzer.yol(ag.VERI, "yakin").unlink()
assert benzer.ara(ag, "ben") == []
for s in sunucular: s.shutdown(); s.server_close()
print("benzer: tamam")
