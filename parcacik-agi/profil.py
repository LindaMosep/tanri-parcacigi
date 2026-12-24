#!/usr/bin/env python3
"""Profil: sahibin GitHub profili, gecmisi ve buradaki isleri. Projelere yazmaz.
python3 -I profil.py    GitHub'in herkese acik bilgisini ceker, sayfayi yeniler
Disari yalniz kullanici adi gider. Sonuc moduller/profil/ icinde, git'e girmez."""
import base64, datetime, html, json, re, subprocess, urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parent
PROJELER = KOK.parent
WINDOWS = Path("/mnt/kai/c/Users/efe_e/Projects")   # salt okunur
DEPO = KOK / "moduller" / "profil"
YUZLER = KOK / "veri" / "yuzler.json"   # adlar ve alanlar; git'e girmez, aga cikmaz
AD = "LindaMosep"
# Profil README'sindeki anlatidan, Turkce ozet. Sayilar sahibin kendi beyanidir.
GECMIS = [
    ("Mart 2021", "Lisedeyken oyun yapmak için Unity'de C# öğrendi. İlk commit 28 Mart 2021."),
    ("2021–2022", "Eğlencesine Discord botu yazdı. Ağustos 2022'de bu tam zamanlı iş oldu."),
    ("Ekim 2024'e kadar", "Yapay zekâsız, elle yazılan 400'den çok proje."),
    ("Kasım 2022 – Aralık 2025", "Bybit bot lideri. UID doğrulama botu: 500+ sunucu ve kanalda 50 bin+ UID."),
    ("Nisan 2026'dan beri", "Yapay zekâ ajanlarıyla çalışıyor. Neyin yayınlanacağına kendi karar veriyor."),
]

def iste(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "generic-client"}), timeout=20) as c:
        return c.read()

def git(d, *a):
    s = subprocess.run(["git", "-c", f"safe.directory={d}", "-c", "core.fsmonitor=false", "--no-optional-locks",
                        "-C", str(d), *a], capture_output=True)
    return s.stdout.decode(errors="replace").strip() if not s.returncode else ""

def baslik(d):
    for ad in ("OKU.md", "README.md"):
        f = d / ad
        if f.is_file():
            for s in f.read_text(errors="replace").split("\n"):
                if s.startswith("# "): return s[2:].strip()
    return ""

def isler(kok):
    """Git deposu olan projeler: ad, baslik, commit sayisi, ilk ve son gun, GitHub deposu."""
    L = []
    if not kok.is_dir(): return L
    for d in sorted(kok.iterdir()):
        if d.is_symlink() or not (d / ".git").exists() or d.name == "acik-kaynak": continue
        gunler = git(d, "log", "--format=%as").split()
        if not gunler: continue
        m = re.search(rf"github\.com[:/]{AD}/([\w.-]+?)(?:\.git)?$", git(d, "config", "--get", "remote.origin.url"), re.I)
        L.append({"ad": d.name, "baslik": baslik(d), "commit": len(gunler), "ilk": min(gunler), "son": max(gunler),
                  "depo": m.group(1) if m else None})
    return L

def topla():
    u = json.loads(iste(f"https://api.github.com/users/{AD}"))
    R = json.loads(iste(f"https://api.github.com/users/{AD}/repos?per_page=100&sort=pushed"))
    acik = [{"ad": r["name"], "dil": r["language"], "aciklama": r["description"], "fork": r["fork"],
             "ilk": r["created_at"][:10], "son": r["pushed_at"][:10]} for r in R]
    win = isler(WINDOWS)
    adlar = {r["ad"].lower() for r in acik}
    v = {"an": datetime.date.today().isoformat(),
         "kimlik": {a: u.get(a) for a in ("login", "name", "bio", "company", "location", "blog", "followers", "public_repos")},
         "resim": "data:image/png;base64," + base64.b64encode(iste(u["avatar_url"] + "&s=240")).decode(),
         "yuzler": json.loads(YUZLER.read_text()) if YUZLER.is_file() else None,
         "gecmis": GECMIS, "acik": acik,
         "kapali": [p for p in win if p["depo"] and p["depo"].lower() not in adlar],
         "burada": isler(PROJELER)}
    DEPO.mkdir(parents=True, exist_ok=True)
    (DEPO / "profil.json").write_text(json.dumps(v, ensure_ascii=False))
    (DEPO / "profil.html").write_text(sayfa(v))
    return v

def sayfa(v):
    e = lambda s: html.escape(str(s or ""))
    k = v["kimlik"]
    def bolum(ad, L, satir, acik=""):
        return f"<details{acik}><summary>{ad} ({len(L)})</summary><ul>{''.join(f'<li>{satir(x)}</li>' for x in L)}</ul></details>"
    def yerel(p):
        return (f"<b>{e(p['depo'] or p['ad'])}</b><br>{e(p['baslik'])}<br>"
                f"<small>{p['commit']} commit · {p['ilk']} – {p['son']}</small>")
    def depo(r):
        return (f"<b>{e(r['ad'])}</b>{' (fork)' if r['fork'] else ''}<br>{e(r['aciklama'])}<br>"
                f"<small>{e(r['dil'])} · {r['ilk'][:4]}</small>")
    gecmis = "".join(f"<li><b>{e(a)}</b><br>{e(b)}</li>" for a, b in v["gecmis"])
    y = v.get("yuzler")
    yuzler = (f"<h2>Adlar ve alanlar</h2><p>{e(y['not'])}</p><ul>"
              + "".join(f"<li><b>{e(a)}</b><br>{e(b)}</li>" for a, b in y["liste"]) + "</ul>") if y else ""
    yeni = lambda L: sorted(L, key=lambda p: p["son"], reverse=True)
    return ('<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        f"<title>{e(k['name'])}</title><style>body{{font:20px/1.45 Lexend,sans-serif;background:#111;color:#eee;"
        "margin:24px auto;padding:0 16px;max-width:60ch}img{width:120px;border-radius:50%}"
        "summary{cursor:pointer;padding:12px 0;font-weight:700;color:#8cf}li{margin:12px 0;overflow-wrap:anywhere}"
        "small{font-size:17px;color:#bbb}</style>"
        f"<img src=\"{v['resim']}\" alt=\"\"><h1>{e(k['name'])}</h1><p><b>{e(k['bio'])}</b><br>"
        f"{e(k['location'])} · {e(k['blog'])}<br>{k['public_repos']} açık depo · {k['followers']} takipçi</p>"
        f"{yuzler}<h2>Geçmiş</h2><ul>{gecmis}</ul><h2>İşler</h2>"
        + bolum("Burada yapılanlar", yeni(v["burada"]), yerel)
        + bolum("Kapalı GitHub depoları (Windows diskindekiler)", yeni(v["kapali"]), yerel)
        + bolum("Açık GitHub depoları", v["acik"], depo)
        + f"<p><small>GitHub'dan alındığı gün: {v['an']}</small></p></html>")

def al(veri=None):
    """Agdan istenen profil; resim ve adlar haric."""
    f = DEPO / "profil.json"
    if not f.is_file(): raise ValueError("profil henüz toplanmadı")
    return {a: d for a, d in json.loads(f.read_text()).items() if a not in ("resim", "yuzler")}

if __name__ == "__main__":
    v = topla()
    print(len(v["acik"]), "açık,", len(v["kapali"]), "kapalı,", len(v["burada"]), "buradaki iş")
