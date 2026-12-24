#!/usr/bin/env python3
"""Kai Code modulleri: matriste yayinlanan parcalar ve tasarimla baglari. Yalniz okuma.
python3 -I kod.py   baglari yazar"""
import ast, hashlib, json, re
from pathlib import Path

KOK = Path(__file__).resolve().parent
PROJELER = KOK.parent
# Yayinlanan dosyalar tek tek yazili: veri, gecmis ve ortam klasorleri giremez.
MODULLER = {"ortak.py": "yollar ve merkeze istek", "baglanti.py": "Kai'yi izleme", "kai_code.py": "terminal penceresi",
            "komutlar.py": "/ komutları", "web.py": "sayfa sunucusu", "web.js": "sayfa davranışı"}
TASARIM = {"kai-code/gorunum.py": "terminal renk ve düzeni", "kai-code/web.html": "sayfa iskeleti",
           "kai-code/web.css": "sayfa stili", "yazi-kurali/Lexend.ttf": "yazı tipi"}

def yollar():
    return {**{f"kai-code/{a}": ("kod", n) for a, n in MODULLER.items()}, **{y: ("tasarım", n) for y, n in TASARIM.items()}}

def kullanir(yol, metin):
    """Dosyanin adiyla andigi ya da ice aktardigi oteki parcalar."""
    hepsi = {Path(y).name: y for y in yollar()}
    if yol.endswith(".py"):
        adlar = set()
        for n in ast.walk(ast.parse(metin)):
            if isinstance(n, ast.Import): adlar |= {a.name + ".py" for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module: adlar.add(n.module + ".py")
            elif isinstance(n, ast.Constant) and isinstance(n.value, str): adlar.add(n.value.rsplit("/", 1)[-1])
    elif yol.endswith((".html", ".css", ".js")):
        adlar = set(re.findall(r"""["'(]/?([\w.-]+\.(?:js|css|ttf))["')]""", metin))
    else: adlar = set()
    return sorted(hepsi[a] for a in adlar if a in hepsi and hepsi[a] != yol)

def harita(veri=None):
    """Agdan istenen ozet: her parca, kimligi ve kullandigi parcalar."""
    L = []
    for yol, (tur, ne) in yollar().items():
        f = PROJELER / yol
        if not f.is_file(): continue
        b = f.read_bytes()
        L.append({"yol": yol, "tur": tur, "ne": ne, "sha": hashlib.sha256(b).hexdigest(), "boy": len(b),
                  "kullanir": [] if f.suffix == ".ttf" else kullanir(yol, b.decode())})
    return L

def al(yol):
    """Yayindaki bir parcanin metni. Listede olmayan yol okunmaz."""
    if yol not in yollar() or yol.endswith(".ttf"): raise ValueError("yayında yok")
    return (PROJELER / yol).read_text()

if __name__ == "__main__":
    print(json.dumps(harita(), ensure_ascii=False, indent=1))
