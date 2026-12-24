#!/usr/bin/env python3
"""Matrisi uzay gorunumu olarak tek dosyaya yazar: veri/uzay.html
python3 -I goruntu.py AD      AD'nin gozunden su anki ag
python3 -I goruntu.py --ornek uydurma uyelerle deneme (veri/uzay-ornek.html)"""
import base64, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ag, kod

SABLON = Path(__file__).resolve().parent / "uzay.html"
YAZI = Path.home() / ".local/share/fonts/Lexend.ttf"

def sayfa(m, bakan, ornek=False, imza=None):
    """m: ag.matris ciktisi. Sayfaya adlar, ulasma ve imza satirlari girer; kimlik ve imza baytlari girmez."""
    satirlar = [ag.okunur(k) for L in (imza or {}).values() for k in L]
    veri = {"kod": kod.harita(), "m": m, "bakan": bakan, "imza": satirlar, "agirlik": {h: sum(k.get("adet", 1) for k in L) for h, L in (imza or {}).items()}, "ornek": ornek, "an": time.strftime("%d.%m.%Y %H:%M")}
    font = base64.b64encode(YAZI.read_bytes()).decode() if YAZI.exists() else ""
    return (SABLON.read_text().replace("__FONT__", font)
            .replace("__VERI__", json.dumps(veri).replace("<", "\\u003c")))

def ornek():
    adlar = ["pc", "goz", "telefon", "tablet", "kamera"]
    acik = {"pc", "goz", "telefon", "tablet"}
    return {a: {h: h in acik for h in adlar if h != a} if a in acik else None for a in adlar}

def main(a):
    if len(a) != 1: raise SystemExit(__doc__)
    if a[0] == "--ornek": m, bakan, ad = ornek(), "pc", "uzay-ornek.html"
    else:
        if a[0] not in ag.uyeler(): raise SystemExit(f"{a[0]} matriste yok.")
        m, bakan, ad = ag.matris(a[0]), a[0], "uzay.html"
    ag.VERI.mkdir(parents=True, exist_ok=True)
    imza = None if a[0] == "--ornek" else ag.agdan_imzalar(bakan, m)
    (ag.VERI / ad).write_text(sayfa(m, bakan, a[0] == "--ornek", imza))
    print(ag.VERI / ad)

if __name__ == "__main__":
    main(sys.argv[1:])
