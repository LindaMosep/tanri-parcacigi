#!/usr/bin/env python3
"""Is gecmisi: projelerin git dallari ve eski halleri. Yalniz ekler, projelere yazmaz.
python3 -I gecmis.py         topla ve listeyi yenile
Kayitta dosya icerigi yoktur: dal, commit basligi, tarih, degisen dosya adlari."""
import datetime, fcntl, html, json, subprocess, sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
PROJELER = KOK.parent
DEPO = KOK / "moduller" / "gecmis"
ATLA = {"acik-kaynak"}   # baskalarinin kodu

def git(d, *a):
    return subprocess.run(["git", "-c", "core.fsmonitor=false", "-c", "core.quotepath=false", "-C", str(d), *a],
                          capture_output=True, check=True).stdout.decode(errors="replace")

def kayitlar():
    f = DEPO / "kayit.jsonl"
    return [json.loads(s) for s in f.read_text().split("\n") if s] if f.is_file() else []

def durum(K):
    """Kayittan son durum: {proje: {"dallar": {ad: uc ya da None}, "commit": {kimlik: kayit}}}."""
    P = {}
    for k in K:
        p = P.setdefault(k["proje"], {"dallar": {}, "commit": {}})
        if "dal" in k: p["dallar"][k["dal"]] = k["uc"]   # uc None: dal silinmis
        else: p["commit"][k["commit"]] = k
    return P

def dallar(d):
    s = git(d, "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads", "refs/remotes", "refs/tags", "refs/stash")
    return dict(x.split(" ") for x in s.splitlines())

def commitler(d):
    s = git(d, "log", "--all", "--no-ext-diff", "--no-textconv", "--no-renames", "--name-only",
            "--format=%x01%H%x02%P%x02%cI%x02%s%x02")
    for parca in s.split("\x01")[1:]:
        kimlik, ata, tarih, baslik, adlar = parca.split("\x02", 4)
        yield {"commit": kimlik, "ata": ata.split(), "tarih": tarih, "baslik": baslik,
               "dosyalar": [a for a in adlar.split("\n") if a]}

def topla(projeler=None):
    projeler = projeler or PROJELER
    DEPO.mkdir(parents=True, exist_ok=True)
    with open(DEPO / "kilit", "w") as kilit:
        fcntl.flock(kilit, fcntl.LOCK_EX)
        eski = kayitlar()
        P, yeni, hata, gitsiz = durum(eski), [], [], []
        simdi = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
        for d in sorted(projeler.iterdir()):
            if not d.is_dir() or d.is_symlink() or d.name in ATLA: continue
            if not (d / ".git").exists(): gitsiz.append(d.name); continue
            p = P.get(d.name, {"dallar": {}, "commit": {}})
            try:
                simdiki, hepsi = dallar(d), list(commitler(d))
            except (OSError, ValueError, subprocess.CalledProcessError) as h:
                hata.append(f"{d.name}: {type(h).__name__}"); continue
            yeni += [{"proje": d.name, **c} for c in hepsi if c["commit"] not in p["commit"]]
            for ad in sorted(set(simdiki) | set(p["dallar"])):
                if simdiki.get(ad) != p["dallar"].get(ad):
                    yeni.append({"proje": d.name, "dal": ad, "uc": simdiki.get(ad), "gorulme": simdi})
        with open(DEPO / "kayit.jsonl", "a") as f:
            f.writelines(json.dumps(k, ensure_ascii=False) + "\n" for k in yeni)
        sayfa(durum(eski + yeni), gitsiz)
    return len(yeni), hata

def kisa(ad):
    return ad.removeprefix("refs/heads/").removeprefix("refs/")

def sayfa(P, gitsiz):
    """Modul penceresinde acilan liste."""
    e = html.escape
    govde = ""
    for ad, p in sorted(P.items()):
        dal = "".join(f"<li>{e(kisa(a))}: {u[:7] if u else 'silindi'}</li>" for a, u in sorted(p["dallar"].items()))
        hal = "".join(f"<li>{e(c['tarih'][:16].replace('T', ' '))} · {c['commit'][:7]} · {e(c['baslik'])}</li>"
                      for c in sorted(p["commit"].values(), key=lambda c: c["tarih"], reverse=True))
        govde += f"<details><summary>{e(ad)}: {len(p['dallar'])} dal, {len(p['commit'])} eski hal</summary><ul>{dal}</ul><ul>{hal}</ul></details>"
    if gitsiz: govde += f"<p>Git'i olmayan, geçmişi tutulamayan: {e(', '.join(gitsiz))}</p>"
    (DEPO / "liste.html").write_text(
        '<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        "<title>İş geçmişi</title><style>body{font:20px/1.45 Lexend,sans-serif;background:#111;color:#eee;margin:24px;max-width:60ch}"
        "summary{cursor:pointer;padding:8px 0;font-weight:700}li{overflow-wrap:anywhere}</style>"
        f"<h1>İş geçmişi</h1>{govde}</html>")

def liste(veri=None):
    """Agdan istenen ozet: her projenin dallari ve eski hal sayisi."""
    return {ad: {"dallar": p["dallar"], "commit": len(p["commit"])} for ad, p in durum(kayitlar()).items()}

def al(istek):
    """Agdan istenen eski haller, yeniden eskiye: {"proje":..., "dal":..., "bas":...}."""
    if isinstance(istek, str): istek = json.loads(istek) if istek.startswith("{") else {"proje": istek}
    p = durum(kayitlar()).get(str(istek["proje"]))
    if not p: raise ValueError("kayıtta yok")
    C, bas = p["commit"], max(0, int(istek.get("bas", 0)))
    secilen = C
    if istek.get("dal"):
        dal = str(istek["dal"])
        uc = p["dallar"].get(dal) or p["dallar"].get("refs/heads/" + dal)
        if not uc: raise ValueError("dal yok")
        secilen, sira = set(), [uc]
        while sira:   # dalin ucundan atalara
            k = sira.pop()
            if k in C and k not in secilen: secilen.add(k); sira += C[k]["ata"]
    L = sorted((C[k] for k in secilen), key=lambda c: c["tarih"], reverse=True)
    return {"toplam": len(L), "kayit": [{**c, "dosyalar": c["dosyalar"][:50]} for c in L[bas:bas + 100]]}

if __name__ == "__main__":
    n, hata = topla()
    print(f"{n} yeni kayıt.", *hata, sep="\n")
    sys.exit(1 if hata else 0)
