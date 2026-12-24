#!/usr/bin/env python3
"""Matrisin CLI bolumu: komut satiri araclari, tasarim dosyalari ve altlarindaki imzalar.
python3 -I cli.py     veri/cli.html dosyasini yazar
Imza = git commit'indeki Co-Authored-By satiri. Kriptografik kanit degildir."""
import base64, html, json, re, shutil, subprocess, sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
import tasarim

PROJELER = KOK.parent
CIKTI = KOK / "veri" / "cli.html"
YAZI = Path.home() / ".local/share/fonts/Lexend.ttf"
SON = 3   # arac basina gosterilen imza; cok veri tutulmaz

# (ad, komut, proje, projede bu araca ait dosyalar). Projesi olmayan arac disaridan kuruludur.
CLILER = [
    ("Kai Code", "kai-code", "kai-code", r".*"),
    ("Parçacık ağı", "ag.py", "parcacik-agi", r"(ag|goruntu|cli)\.py|uzay\.html"),
    ("Claude Code", "claude", None, None),
    ("Anthropic CLI", "ant", None, None),
    ("uv", "uv", None, None),
]

def surum(komut):
    """Yalniz disaridan kurulu araclara --version sorulur; bulunamazsa None."""
    yol = shutil.which(komut) or shutil.which(komut, path=str(Path.home() / ".local/bin"))
    if not yol: return None
    try: s = subprocess.run([yol, "--version"], capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired): return "sürüm okunamadı"
    m = re.search(r"\d+(\.\d+)+", s.stdout)
    return m.group() if m else "sürüm okunamadı"

def imzalar(d, desen):
    """Araca ait dosyalara dokunan son commit'ler."""
    if not (d / ".git").exists(): return []
    try:
        s = subprocess.run(["git", "-c", "core.fsmonitor=false", "-c", "core.quotepath=false", "-C", str(d), "log",
                            "--no-ext-diff", "--no-textconv", "--name-only", "--date=format:%d.%m %H:%M",
                            "--format=%x01%h%x02%ad%x02%s%x02%(trailers:key=Co-Authored-By,valueonly,separator=%x2C)%x02"],
                           capture_output=True, check=True, text=True, errors="replace").stdout
    except (OSError, subprocess.CalledProcessError): return []
    son = []
    for parca in s.split("\x01")[1:]:
        kimlik, an, baslik, kim, dosyalar = parca.split("\x02")
        if not any(re.fullmatch(desen, x) for x in dosyalar.split("\n") if x): continue
        kim = ", ".join(re.sub(r"\s*<[^>]*>", "", k).strip() for k in kim.split(",") if k.strip())   # e-posta girmez
        son.append({"commit": kimlik, "an": an, "baslik": baslik, "kim": kim})
        if len(son) == SON: break
    return son

def bolum(_=None, projeler=None):
    """Sayfanin ve agdaki cli-liste isinin verisi. Tasarim baglari arsiv kaydindan gelir."""
    projeler = projeler or PROJELER
    K, sonuc = tasarim.kayitlar(), []
    for ad, komut, proje, desen in CLILER:
        s = {"ad": ad, "komut": komut, "proje": proje, "surum": None, "tasarim": [], "imza": []}
        if proje:
            s["imza"] = imzalar(projeler / proje, desen)
            s["surum"] = s["imza"][0]["commit"] if s["imza"] else None
            # moduller/ altindaki uretilmis listeler tasarim sayilmaz
            s["tasarim"] = sorted({k["yol"] for k in K if k["proje"] == proje and re.fullmatch(desen, k["yol"])
                                   and Path(k["yol"]).suffix in (".html", ".css", ".svg", ".glsl")
                                   and not k["yol"].startswith("moduller/")})
        else:
            s["surum"] = surum(komut)
            if not s["surum"]: continue
        sonuc.append(s)
    return sonuc

def sayfa(B):
    e = html.escape
    font = base64.b64encode(YAZI.read_bytes()).decode() if YAZI.exists() else ""
    kartlar = ""
    for s in B:
        sur = f"sürüm {e(s['surum'])}" if s["surum"] else "sürüm yok"
        bag = "".join(f"<li>{e(y)}</li>" for y in s["tasarim"])
        imza = "".join(f"<li><b>{e(i['kim'] or 'imzasız')}</b><br>{e(i['commit'])} · {e(i['an'])}<br>{e(i['baslik'])}</li>"
                       for i in s["imza"])
        kartlar += (f"<section><div class='sira'><div class='arac'><h2>{e(s['ad'])}</h2><p>{e(s['komut'])} · {sur}</p></div>"
                    + (f"<div class='cizgi'></div><ul class='tasarim'>{bag}</ul>" if bag else "<p class='yok'>Tasarım bağı yok</p>")
                    + "</div>" + (f"<h3>İmzalar</h3><ul class='imza'>{imza}</ul>" if imza else "<p class='yok'>İmza yok</p>")
                    + "</section>")
    return ("<!doctype html><html lang='tr'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>Matris: CLI'lar</title><style>@font-face{{font-family:L;src:url(data:font/ttf;base64,{font})}}"
            "body{margin:0;padding:24px;background:#02030a;color:#eef2ff;font:20px/1.45 L,system-ui,sans-serif}"
            "main{max-width:44em}h1{font-size:28px;margin:0}h2{font-size:22px;margin:0}h3{font-size:20px;margin:16px 0 4px}"
            "p{margin:0;color:#aab4d4}section{border-top:1px solid #26305c;padding:24px 0}"
            ".sira{display:flex;align-items:center;flex-wrap:wrap}ul{list-style:none;margin:0;padding:0}"
            ".arac{border:2px solid #6fd3ff;border-radius:12px;padding:12px 16px}.cizgi{width:48px;height:2px;background:#6fd3ff}"
            ".tasarim{border-left:2px solid #6fd3ff;padding:4px 0 4px 12px;overflow-wrap:anywhere}.sira>.yok{margin-left:24px}"
            ".imza li{margin:0 0 12px;color:#aab4d4;overflow-wrap:anywhere}.imza b{color:#eef2ff}"
            "@media(max-width:600px){body{font-size:17px;padding:14px}}</style>"
            f"<main><h1>Matris: CLI'lar</h1><p>{len(B)} araç. İmza, commit'teki yazar satırıdır; kanıt değildir.</p>"
            f"{kartlar}</main></html>")

def yaz():
    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    CIKTI.write_text(sayfa(bolum()))
    return CIKTI

if __name__ == "__main__":
    print(yaz())
