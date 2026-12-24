#!/usr/bin/env python3
"""Tasarim arsivi: projelerdeki butun tasarim dosyalari, eski surumleriyle. Yalniz ekler, hic silmez.
python3 -I tasarim.py         topla ve listeyi yenile"""
import base64, fcntl, hashlib, html, json, os, re, subprocess, sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
PROJELER = KOK.parent
DEPO = KOK / "moduller" / "tasarim"
UZANTI = {".html", ".css", ".glsl", ".svg"}
EK = {".js", ".json", ".ttf", ".woff", ".woff2", ".png", ".jpg", ".webp", ".md"}   # yalniz tasarim klasorlerinde
KLASOR = re.compile(r"(^|/)(soz-ekrani|yuz|sahne|gorsel|imza|yazi|fonts|docs/design|web/public|yazi-kurali)(/|$)")
DISARIDA = {"node_modules", ".git", "veri", "dist", "build", "__pycache__"}
ATLA = {"acik-kaynak"}   # baskalarinin kodu
PARCA = 512 * 1024

def tasarim_mi(tam):
    """tam: 'proje/klasor/dosya'."""
    p = Path(tam)
    if DISARIDA & set(p.parts) or any(x.startswith(".") for x in p.parts): return False
    u = p.suffix.lower()
    return u in UZANTI or (u in EK and bool(KLASOR.search(p.parent.as_posix())))

def git(d, *a, girdi=None):
    return subprocess.run(["git", "-C", str(d), *a], input=girdi, capture_output=True, check=True).stdout

def gecmis(d):
    """Butun dallardaki her surum: (yol, nesne kimligi)."""
    for s in git(d, "rev-list", "--all", "--objects").decode(errors="replace").splitlines():
        kimlik, _, yol = s.partition(" ")
        if yol and tasarim_mi(f"{d.name}/{yol}"): yield yol, kimlik

def calisma(d):
    for kok, alt, dosyalar in os.walk(d):
        alt[:] = [a for a in alt if a not in DISARIDA and not a.startswith(".")]
        for ad in dosyalar:
            p = Path(kok) / ad
            if not p.is_symlink() and DEPO not in p.parents and tasarim_mi(p.relative_to(d.parent).as_posix()): yield p

def kayitlar():
    f = DEPO / "kayit.jsonl"
    return [json.loads(s) for s in f.read_text().splitlines() if s] if f.is_file() else []

def topla(projeler=None):
    projeler = projeler or PROJELER
    (DEPO / "dosya").mkdir(parents=True, exist_ok=True)
    with open(DEPO / "kilit", "w") as kilit:
        fcntl.flock(kilit, fcntl.LOCK_EX)
        eski = kayitlar()
        var = {(k["proje"], k["yol"], k["sha"]) for k in eski}
        gorulen = {k["git"] for k in eski if "git" in k}
        yeni, hata = [], []
        def ekle(proje, yol, veri, **ek):
            sha = hashlib.sha256(veri).hexdigest()
            hedef = DEPO / "dosya" / sha
            if not hedef.is_file():
                gecici = hedef.with_suffix(".gecici"); gecici.write_bytes(veri); os.replace(gecici, hedef)
            if (proje, yol, sha) not in var or ek:
                var.add((proje, yol, sha)); yeni.append({"proje": proje, "yol": yol, "sha": sha, "boy": len(veri), **ek})
        for d in sorted(projeler.iterdir()):
            if not d.is_dir() or d.is_symlink() or d.name in ATLA: continue
            try:
                if (d / ".git").exists():
                    for yol, kimlik in gecmis(d):
                        anahtar = f"{d.name}:{yol}:{kimlik}"
                        if anahtar not in gorulen: ekle(d.name, yol, git(d, "cat-file", "blob", kimlik), git=anahtar)
                for p in calisma(d): ekle(d.name, p.relative_to(d).as_posix(), p.read_bytes())
            except (OSError, subprocess.CalledProcessError) as h: hata.append(f"{d.name}: {type(h).__name__}")
        with open(DEPO / "kayit.jsonl", "a") as f:
            f.writelines(json.dumps(k, ensure_ascii=False) + "\n" for k in yeni)
        sayfa(eski + yeni)
    return len(yeni), hata

def sayfa(K):
    """Modul penceresinde acilan liste."""
    P = {}
    for k in K: P.setdefault(k["proje"], {}).setdefault(k["yol"], set()).add(k["sha"])
    govde = "".join(
        f"<details><summary>{html.escape(p)}: {len(y)} dosya, {sum(map(len, y.values()))} sürüm</summary><ul>"
        + "".join(f"<li>{html.escape(a)} ({len(s)})</li>" for a, s in sorted(y.items())) + "</ul></details>"
        for p, y in sorted(P.items()))
    (DEPO / "liste.html").write_text(
        '<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        "<title>Tasarım arşivi</title><style>body{font:20px/1.45 Lexend,sans-serif;background:#111;color:#eee;margin:24px;max-width:60ch}"
        "summary{cursor:pointer;padding:8px 0;font-weight:700}li{overflow-wrap:anywhere}</style>"
        f"<h1>Tasarım arşivi</h1><p><b>{len({k['sha'] for k in K})} ayrı dosya saklı.</b></p>{govde}</html>")

def liste(bas=0):
    """Agdan istenen liste, parca parca."""
    K = sorted({(k["proje"], k["yol"], k["sha"], k["boy"]) for k in kayitlar()})
    bas = max(0, int(bas or 0))
    return {"toplam": len(K), "kayit": K[bas:bas + 1000]}

def al(istek):
    """Agdan istenen dosya: {"sha":..., "bas":...}. Yalniz arsivdeki kimlikler okunur."""
    if isinstance(istek, str): istek = json.loads(istek) if istek.startswith("{") else {"sha": istek}
    sha, bas = str(istek["sha"]), max(0, int(istek.get("bas", 0)))
    if not re.fullmatch(r"[0-9a-f]{64}", sha) or not (DEPO / "dosya" / sha).is_file(): raise ValueError("arşivde yok")
    with open(DEPO / "dosya" / sha, "rb") as f:
        boy = os.fstat(f.fileno()).st_size; f.seek(bas)
        return {"toplam": boy, "veri": base64.b64encode(f.read(PARCA)).decode()}

if __name__ == "__main__":
    n, hata = topla()
    print(f"{n} yeni kayıt.", *hata, sep="\n")
    sys.exit(1 if hata else 0)
