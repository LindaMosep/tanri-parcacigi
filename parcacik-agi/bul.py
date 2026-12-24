#!/usr/bin/env python3
"""Ağda tek aramada yayınlar, hublar ve topluluklar.
python3 -I bul.py BEN [SOZCUK]
Yayın: görmene izin olanlar. Hub: matristeki üyelikler. Topluluk: benzer kişilerin kartları."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ag, benzer, canli


def bul(ben, soz=""):
    uye = ag.uyeler()
    soz = "".join(benzer.sade([soz]))
    uyar = lambda *x: not soz or any(soz in y for y in benzer.sade(list(x)))
    def sor(h):
        try: return h, ag.sor(ben, h, {"tur": "bul"}, 2)
        except (OSError, ValueError, KeyError): return h, []   # kapalı ya da eski sürüm
    yayin = {}
    with ThreadPoolExecutor(8) as havuz:
        for h, L in havuz.map(sor, [x for x in uye if x != ben]):
            for b in L if isinstance(L, list) else []:
                y = b.get("yayinci") if isinstance(b, dict) else None
                if y == ben or not canli.gecerli(b, uye, y) or not canli.izinli(b["gorunurluk"], uye[ben]): continue
                e = yayin.setdefault(y, {"yayinci": y, "an": 0, "kaynak": []})
                e["kaynak"].append(h)
                if b["an"] > e["an"]: e.update(an=b["an"], baslik=b["baslik"], etiket=b["etiket"], gorunurluk=b["gorunurluk"])
    hub = {}
    for ad, u in uye.items():
        for x in u.get("hublar", []): hub.setdefault(x, []).append(ad)
    yayinlar = [e for y, e in sorted(yayin.items())
                if uyar(y, e["baslik"], *e["etiket"], *uye[y].get("hublar", []))]
    hublar = [{"hub": x, "uyeler": sorted(L), "yayinda": sorted(set(L) & set(yayin))}
              for x, L in sorted(hub.items()) if uyar(x, *L)]
    try: kisiler, not_ = benzer.ara(ag, ben, soz=soz), ""
    except ValueError as h: kisiler, not_ = [], str(h)
    return {"yayinlar": yayinlar, "hublar": hublar, "kisiler": kisiler, "not": not_}


def main(a):
    if not a or len(a) > 2: raise SystemExit(__doc__)
    ben = a[0]
    if ben not in ag.uyeler(): raise SystemExit(f"{ben} matriste yok.")
    r = bul(*a)
    print("Yayınlar")
    for y in r["yayinlar"]:
        print(f"  {y['baslik'] or y['yayinci']}  ({y['yayinci']}, {len(y['kaynak'])} kaynak)")
        print(f"    izle: python3 -I canli.py {ben} {y['yayinci']} | ffplay -")
    if not r["yayinlar"]: print("  yok")
    print("Hublar")
    for h in r["hublar"]:
        print(f"  {h['hub']}: {', '.join(h['uyeler'])}" + (f"  · yayında: {', '.join(h['yayinda'])}" if h["yayinda"] else ""))
    if not r["hublar"]: print("  yok")
    print("Topluluklar (benzer kişiler)")
    for k in r["kisiler"]:
        print(f"  {k['kim']}  %{k['puan']}")
        for x in benzer.ALANLAR:
            if k.get(x): print(f"    {x}: {', '.join(k[x])}")
    if not r["kisiler"]: print(f"  yok" + (f": {r['not']}" if r["not"] else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
