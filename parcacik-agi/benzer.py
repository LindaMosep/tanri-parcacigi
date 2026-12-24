#!/usr/bin/env python3
"""Benzer kisiler: beyinleri uyusanlar birbirini yayin, hub ve topluluk aramasinda bulur.
python3 -I benzer.py kart AD [yayin=a,b] [hub=..] [topluluk=..]   kartini ac
python3 -I benzer.py kart AD                  kartini gor
python3 -I benzer.py kapat AD                 kartini kapat
python3 -I benzer.py ara AD [yayin|hub|topluluk] [SOZCUK]
Beyin elle yazilmaz: kisiligin acik bolumlerinden gelir (kisilik.py)."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kisilik

ALANLAR = ("yayin", "hub", "topluluk")
SINIR = 30                  # alan basina en cok soz; her seyi yazip herkesle eslesmeyi sinirlar
ORTAK, PUAN = 2, 20         # uyusma: en az 2 ortak soz ve yuzde 20

def sade(liste):
    """Kucuk harf (Turkce I/İ), bos ve tekrar yok."""
    if not isinstance(liste, list): return []
    s = (" ".join(str(x).replace("İ", "i").replace("I", "ı").lower().split())[:40] for x in liste[:SINIR])
    return list(dict.fromkeys(x for x in s if x))

def yol(veri, ad):
    return Path(veri) / "kart" / f"{ad}.json"

def kart(veri, ad):
    """Acik kart ya da None. Kart yoksa kisi aramada gorunmez."""
    try: return json.loads(yol(veri, ad).read_text())
    except (OSError, ValueError): return None

def beyin_sozleri(veri, ad):
    return sade(kisilik.sozler(ad, veri))

def ac(veri, ad, alanlar):
    k = {a: sade(alanlar.get(a, [])) for a in ALANLAR}
    if len(beyin_sozleri(veri, ad)) < ORTAK:
        raise ValueError(f"önce kişiliğinde en az {ORTAK} etiket aç (kisilik.py)")
    yol(veri, ad).parent.mkdir(parents=True, exist_ok=True)
    yol(veri, ad).write_text(json.dumps(k, ensure_ascii=False))
    return k

def yanit(veri, ad, beyin):
    """Sorulan parcacikta calisir. Uyusmuyorsa hicbir sey soylemez; uyusuyorsa yalniz ortak beyin sozleri gider."""
    k, o = kart(veri, ad), set(sade(beyin))
    if not k: return None
    b = set(beyin_sozleri(veri, ad))
    ortak = sorted(o & b)
    puan = round(100 * len(ortak) / len(o | b)) if ortak else 0
    if len(ortak) < ORTAK or puan < PUAN: return None
    return {"puan": puan, "ortak": ortak, **{a: k[a] for a in ALANLAR}}

def ara(ag, ad, alan=None, soz=""):
    """Ulasilan uyelerden beyni uyusanlar, en uyusan basta. Kendi karti kapali olan arayamaz."""
    if alan and alan not in ALANLAR: raise ValueError("alan: yayin, hub ya da topluluk")
    benim = kart(ag.VERI, ad)
    if not benim: raise ValueError("önce kendi kartını aç")
    soz, bulunan = "".join(sade([soz])), []
    for h in ag.uyeler():
        if h == ad: continue
        try: c = ag.sor(ad, h, {"tur": "benzer", "beyin": beyin_sozleri(ag.VERI, ad)}, 2)
        except (OSError, ValueError, KeyError): continue   # kapali ya da eski surum
        if not c: continue
        yerler = [x for a in ([alan] if alan else ALANLAR) for x in sade(c.get(a))]
        if (alan and not yerler) or (soz and not any(soz in x for x in yerler + c["ortak"])): continue
        bulunan.append({"kim": h, **c})
    return sorted(bulunan, key=lambda b: (-b["puan"], b["kim"]))

def main(a):
    import ag
    if len(a) < 2 or a[0] not in ("kart", "kapat", "ara"): raise SystemExit(__doc__)
    komut, ad, ek = a[0], a[1], a[2:]
    if ad not in ag.uyeler(): raise SystemExit(f"{ad} matriste yok.")
    try:
        if komut == "kapat":
            yol(ag.VERI, ad).unlink(missing_ok=True); print("Kart kapalı.")
        elif komut == "kart":
            if ek:
                if not all(re.fullmatch(rf"({'|'.join(ALANLAR)})=.*", x) for x in ek): raise SystemExit(__doc__)
                ac(ag.VERI, ad, {x.split("=", 1)[0]: x.split("=", 1)[1].split(",") for x in ek})
            k = kart(ag.VERI, ad)
            if not k: return print("Kart kapalı.")
            print(f"beyin: {', '.join(beyin_sozleri(ag.VERI, ad))}")
            for x in ALANLAR: print(f"{x}: {', '.join(k.get(x, []))}")
        else:
            L = ara(ag, ad, *ek[:2])
            if not L: return print("Uyuşan kimse bulunamadı.")
            for b in L:
                print(f"{b['kim']}  %{b['puan']}  ortak: {', '.join(b['ortak'])}")
                for x in ALANLAR:
                    if b[x]: print(f"  {x}: {', '.join(b[x])}")
    except ValueError as e: raise SystemExit(f"Olmadı: {e}")

if __name__ == "__main__":
    main(sys.argv[1:])
