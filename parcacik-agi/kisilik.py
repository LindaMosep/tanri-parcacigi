#!/usr/bin/env python3
"""Kişilik: ağdaki her kişinin beyni. Dört bölüm: zevk, tercih, yaşantı, alan. Uyumlu kişi bunlardan bulunur.
python3 -I kisilik.py topla             sahibin kişiliğini buradaki kaynaklardan doldurur
python3 -I kisilik.py ekle AD BÖLÜM ETİKET
python3 -I kisilik.py cikar AD BÖLÜM ETİKET
python3 -I kisilik.py ac AD BÖLÜM       bölümü ağa ve eşleşmeye açar (kapat: geri alır)
python3 -I kisilik.py goster AD
python3 -I kisilik.py yon AD YÖN [İSİM]           beyinde ayrı bir yön açar; İSİM zaten kullanılan addır
python3 -I kisilik.py yerlestir AD BÖLÜM ETİKET YÖN
python3 -I kisilik.py adlandir AD YÖN İSİM        büyüyen adsız yöne isim verir
python3 -I kisilik.py yon-ac AD YÖN               yönü ve ismini ağa açar (yon-kapat: geri alır)
Uyumlu kişi araması benzer.py içinde; beyni buradan alır.
Her bölüm kapalı başlar. Kapalı bölüm ağa çıkmaz ve eşleşmede kullanılmaz."""
import json, os, re, sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
DEPO = KOK / "veri/matris/kisilik"
TASARIM = KOK.parent / "tasarim-ekibi/beyin"
PROFIL = KOK / "moduller/profil/profil.json"
YUZLER = KOK / "veri/yuzler.json"
BUYUK = 8    # adsız yön bu kadar etikete ulaşınca kendi ismini alabilir
BOLUMLER = ("zevk", "tercih", "yasanti", "alan")
# Sahibin herkese açık GitHub profilindeki anlatıdan (profil.py, GECMIS) kısa etiketler.
YASANTI = ("oyun yapımı", "discord botu", "bot liderliği", "elle kod yazma", "yapay zekâ ajanlarıyla çalışma")

def sade(s):
    return " ".join(str(s).replace("I", "ı").replace("İ", "i").lower().split())

def yol(ad):
    ad = sade(ad)
    if not re.fullmatch(r"[a-zçğıöşü0-9][a-zçğıöşü0-9 _-]{0,39}", ad): raise ValueError("geçersiz ad")
    return DEPO / f"{ad}.json"

def bolum_adi(b):
    b = sade(b).replace("ş", "s").replace("ı", "i")
    if b not in BOLUMLER: raise ValueError("bölüm: " + ", ".join(BOLUMLER))
    return b

def oku(ad):
    try: return json.loads(yol(ad).read_text(encoding="utf-8"))
    except FileNotFoundError: return {"acik": [], "bolum": {b: {} for b in BOLUMLER}}

def yaz(ad, k):
    y = yol(ad)
    DEPO.mkdir(parents=True, exist_ok=True)
    g = y.with_suffix(".gecici")
    with os.fdopen(os.open(g, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(k, f, ensure_ascii=False, indent=1)
    os.replace(g, y)

def ekle(ad, bolum, etiket, kaynak="kendisi"):
    """Kaynaktan gelen etiket, kişinin çıkardığını geri getirmez; kişinin kendi eklemesi getirir."""
    k, b, e = oku(ad), bolum_adi(bolum), sade(etiket)
    if not 0 < len(e) <= 60: raise ValueError("etiket 1-60 harf olmalı")
    if e not in k["bolum"][b] or kaynak == "kendisi":
        eski = k["bolum"][b].get(e, {})
        k["bolum"][b][e] = {"kaynak": kaynak, **({"yon": eski["yon"]} if "yon" in eski else {})}
        yaz(ad, k)

def cikar(ad, bolum, etiket):
    k, b, e = oku(ad), bolum_adi(bolum), sade(etiket)
    if e not in k["bolum"][b]: raise ValueError("böyle etiket yok")
    k["bolum"][b][e]["cikti"] = True
    yaz(ad, k)

def ac(ad, bolum, acik=True):
    k, b = oku(ad), bolum_adi(bolum)
    k["acik"] = sorted(set(k["acik"]) - {b} | ({b} if acik else set()))
    yaz(ad, k)

def etiketler(k, b):
    return {e for e, v in k["bolum"][b].items() if not v.get("cikti")}

def kisa(s, ne):
    s = " ".join(str(s).split())
    if not (0 < len(s) <= 40 and s.isprintable()): raise ValueError(f"{ne} 1-40 harf olmalı")
    return s

def yon_bul(k, yon):
    y = sade(yon)
    if y not in k.get("yon", {}): raise ValueError("böyle yön yok")
    return y

def yon_etiketleri(k, yon, bolumler=BOLUMLER):
    return sorted(e for b in bolumler for e in etiketler(k, b) if k["bolum"][b][e].get("yon") == yon)

def isim_ver(k, yon, isim):
    isim = kisa(isim, "isim")
    if any(sade(v.get("isim") or "") == sade(isim) for y, v in k["yon"].items() if y != yon):
        raise ValueError("bu isim başka yönde")
    k["yon"][yon]["isim"] = isim

def yon_ac_yeni(ad, yon, isim=None):
    k, y = oku(ad), sade(kisa(yon, "yön"))
    k.setdefault("yon", {}).setdefault(y, {})
    if isim: isim_ver(k, y, isim)
    yaz(ad, k)

def yerlestir(ad, bolum, etiket, yon):
    """Etiket tek yönde durur; bölümü ve açıklığı değişmez."""
    k, b, e = oku(ad), bolum_adi(bolum), sade(etiket)
    if e not in etiketler(k, b): raise ValueError("böyle etiket yok")
    k["bolum"][b][e]["yon"] = yon_bul(k, yon)
    yaz(ad, k)

def adlandir(ad, yon, isim):
    k = oku(ad)
    y = yon_bul(k, yon)
    n = len(yon_etiketleri(k, y))
    if not k["yon"][y].get("isim") and n < BUYUK: raise ValueError(f"yön henüz küçük: {n}/{BUYUK}")
    isim_ver(k, y, isim)
    yaz(ad, k)

def yon_ac(ad, yon, acik=True):
    k = oku(ad)
    k["yon"][yon_bul(k, yon)]["acik"] = acik
    yaz(ad, k)

def acik(ad):
    """Ağın ve eşleşmenin gördüğü: yalnız açık bölümlerin etiketleri, kaynaksız."""
    k = oku(ad)
    c = {b: sorted(etiketler(k, b)) for b in BOLUMLER if b in k["acik"]}
    # Yön kapalıyken ismi ve hangi etiketin ona ait olduğu çıkmaz.
    yonler = {y: {"isim": v.get("isim"), "etiketler": yon_etiketleri(k, y, k["acik"])}
              for y, v in k.get("yon", {}).items() if v.get("acik")}
    if yonler: c["yonler"] = yonler
    return c

def sozler(ad, veri=None):
    """Eşleşmenin kullandığı beyin: açık bölümlerin etiketleri. veri: ağın veri klasörü."""
    y = (Path(veri) / "matris/kisilik" if veri else DEPO) / yol(ad).name
    if not y.is_file(): return []
    k = json.loads(y.read_text(encoding="utf-8"))
    return [e for b in BOLUMLER if b in k["acik"] for e in sorted(etiketler(k, b))]

def topla():
    """Sahip için: tercih tasarım beyninden, alan ve yaşantı GitHub profilinden. Zevk için kaynak yok."""
    for y in sorted(TASARIM.glob("*.json")):
        ekle("sahip", "tercih", json.loads(y.read_text(encoding="utf-8"))["baslik"], "tasarım beyni")
    if PROFIL.is_file():
        for r in json.loads(PROFIL.read_text(encoding="utf-8"))["acik"]:
            if r["dil"] and not r["fork"]: ekle("sahip", "alan", r["dil"], "GitHub")
    for e in YASANTI: ekle("sahip", "yasanti", e, "GitHub profili")
    if YUZLER.is_file():
        for isim, yon in json.loads(YUZLER.read_text(encoding="utf-8"))["liste"]:
            yon_ac_yeni("sahip", yon, isim)
        k = oku("sahip")
        if "geliştirici" in k.get("yon", {}):    # GitHub'dan gelenler geliştirici yönüne
            for b in BOLUMLER:
                for v in k["bolum"][b].values():
                    if v["kaynak"].startswith("GitHub"): v.setdefault("yon", "geliştirici")
            yaz("sahip", k)

# Ağ işi: yalnız okur, yalnız açık bölümleri verir.
def al(ad):
    try: return acik(ad)
    except ValueError: return {"hata": "geçersiz ad"}

def main(a):
    komut, ek = (a[0], a[1:]) if a else ("", [])
    try:
        if komut == "topla" and not ek: topla(); komut, ek = "goster", ["sahip"]
        if komut == "ekle" and len(ek) == 3: ekle(*ek)
        elif komut == "cikar" and len(ek) == 3: cikar(*ek)
        elif komut in ("ac", "kapat") and len(ek) == 2: ac(*ek, komut == "ac")
        elif komut == "yon" and len(ek) in (2, 3): yon_ac_yeni(*ek)
        elif komut == "yerlestir" and len(ek) == 4: yerlestir(*ek)
        elif komut == "adlandir" and len(ek) == 3: adlandir(*ek)
        elif komut in ("yon-ac", "yon-kapat") and len(ek) == 2: yon_ac(*ek, komut == "yon-ac")
        elif komut == "goster" and len(ek) == 1:
            k = oku(ek[0])
            for b in BOLUMLER:
                print(f"{b} ({'açık' if b in k['acik'] else 'kapalı'}): {', '.join(sorted(etiketler(k, b))) or '-'}")
            for y, v in k.get("yon", {}).items():
                n = len(yon_etiketleri(k, y))
                isim = v.get("isim") or ("isim alabilir" if n >= BUYUK else "adsız")
                print(f"yön {y} ({'açık' if v.get('acik') else 'kapalı'}): {isim}, {n} etiket")
        else: raise SystemExit(__doc__)
    except ValueError as e: raise SystemExit(str(e))

if __name__ == "__main__":
    main(sys.argv[1:])
