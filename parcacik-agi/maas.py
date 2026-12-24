"""Kisisel beyinler ve token maaslari. Yalniz havuzu tutanda calisir; cagiran tek kilit altinda cagirir.

Beyin, uyenin kendi yonergesidir; yapay zekasi havuzdan gelir. Her beyne gunde bir token maasi
yatar, uyenin yapay zekaya sordugu her soru bu bakiyeden duser. Token para degildir.

Butun hareketler tam sayi olarak tek deftere (token.jsonl) yazilir; bakiye, geri donusum havuzu ve
katki yalniz defterden hesaplanir. Harcanan token geri donusum havuzuna doner, maas once oradan
odenir, yetmeyen kisim yeni basilir. Her an: bakiyeler + havuz == basilan."""
import contextlib, datetime, fcntl, json, os, secrets, time
from pathlib import Path

MAAS = 10000        # gunluk, havuzu tutan degistirmezse
BIRIKIM = 30        # bakiye en cok bu kadar gunluk maas biriktirir
YONERGE_SINIRI = 2000
TUTAN = "_tutan"    # uye adlarinda alt cizgi olamaz
TUTAN_ADI = "havuzu tutan"
ASIL = Path(__file__).resolve().parent / "veri" / "havuz"


def _oku(yol, yoksa):
    try: return json.loads(yol.read_text(encoding="utf-8"))
    except FileNotFoundError: return yoksa


def _yaz(yol, veri):
    yol.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    g = yol.with_name(yol.name + ".yeni")
    with os.fdopen(os.open(g, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False)
    os.replace(g, yol)


def bugun():
    return datetime.date.today().toordinal()


def _genel(veri):
    return _oku(veri / "maas.json", {}).get("gunluk", MAAS)


@contextlib.contextmanager
def _kilit(veri):
    """Komut satiri ile havuz ayri surecler: deftere ayni anda yazamasinlar."""
    veri.mkdir(parents=True, exist_ok=True, mode=0o700)
    with os.fdopen(os.open(veri / "token.kilit", os.O_WRONLY | os.O_CREAT, 0o600), "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def olaylar(veri=ASIL):
    """Defterdeki olaylar. Satir sonu gelmemis son satir yarim yazimdir; baska bozukluk hatadir."""
    try: ham = (veri / "token.jsonl").read_bytes()
    except FileNotFoundError: return []
    return [json.loads(s) for s in ham.split(b"\n")[:-1]]


def _ekle(veri, olay):
    """Kilit altinda cagrilir."""
    with os.fdopen(os.open(veri / "token.jsonl", os.O_RDWR | os.O_CREAT, 0o600), "r+b") as f:
        ham = f.read()
        f.truncate(ham.rfind(b"\n") + 1)   # yarim kalan satir atilir
        f.seek(0, os.SEEK_END)
        f.write(json.dumps(olay, ensure_ascii=False).encode() + b"\n")
        f.flush(); os.fsync(f.fileno())


def toplam(L):
    """Defterin ozeti; butun sayilar tam sayi."""
    bakiye, gun, katki, harcama, geri, basilan = {}, {}, {}, {}, 0, 0
    for o in L:
        n = o["miktar"]
        if o["tur"] == "maas":
            bakiye[o["kime"]] = bakiye.get(o["kime"], 0) + n
            gun[o["kime"]] = o["gun"]
            geri -= o["geriden"]; basilan += n - o["geriden"]
        elif o["tur"] == "is":
            harcama[o["isteyen"]] = harcama.get(o["isteyen"], 0) + n
            if o["yapan"] != o["isteyen"]: katki[o["yapan"]] = katki.get(o["yapan"], 0) + n
            if o["dus"]:
                bakiye[o["isteyen"]] = bakiye.get(o["isteyen"], 0) - n
                geri += n
        elif o["tur"] == "cikis":   # ayrilanin bakiyesi havuza doner; borcu silinir
            bakiye.pop(o["kimden"], None); gun.pop(o["kimden"], None)
            if n >= 0: geri += n
            else: basilan -= n
        else: raise ValueError(f"Defterde bilinmeyen olay: {o['tur']}")
    return {"bakiye": bakiye, "gun": gun, "katki": katki, "harcama": harcama, "geri": geri, "basilan": basilan}


def _odenecek(t, ad, m):
    """(token, gun) ya da bugunun maasi yatmissa None."""
    gun, son = bugun(), t["gun"].get(ad)
    if son is None: return m, gun
    if gun <= son: return None
    return min((gun - son) * m, max(0, BIRIKIM * m - t["bakiye"].get(ad, 0))), gun


def _hesap(veri, ad):
    """Kilit altinda cagrilir. Havuzu tutandan dusulmez, ona maas da yatmaz."""
    h = _oku(veri / "beyin" / f"{ad or TUTAN}.json", None)
    if h is None:
        h = {"yonerge": "", "ozel": None}
        _yaz(veri / "beyin" / f"{ad or TUTAN}.json", h)
    m = 0 if not ad else _genel(veri) if h.get("ozel") is None else h["ozel"]
    t = toplam(olaylar(veri))
    odeme = _odenecek(t, ad, m) if ad else None
    if odeme:
        n, gun = odeme
        geriden = min(n, max(0, t["geri"]))
        _ekle(veri, {"tur": "maas", "an": time.time(), "kime": ad, "miktar": n, "geriden": geriden, "gun": gun})
    return {"yonerge": h["yonerge"], "ozel": h.get("ozel"), "maas": m, "bakiye": t["bakiye"].get(ad, 0) + (odeme[0] if odeme else 0)}


def hesap(veri, ad):
    """Uyenin beyin hesabi; gecen gunlerin maasi yatirilmis olarak."""
    with _kilit(veri): return _hesap(veri, ad)


def _kaydet(veri, ad, h):
    _yaz(veri / "beyin" / f"{ad or TUTAN}.json", {"yonerge": h["yonerge"], "ozel": h["ozel"]})


def kur(veri, ad, yonerge):
    """Beynin yonergesini yazar; bos metin beyni siler. Bakiye ve maas gunu kalir."""
    if not isinstance(yonerge, str) or len(yonerge) > YONERGE_SINIRI:
        raise ValueError(f"Beyin yönergesi en çok {YONERGE_SINIRI} harf olmalı.")
    h = hesap(veri, ad)
    h["yonerge"] = yonerge.strip()
    _kaydet(veri, ad, h)


def ayarla(veri, miktar, ad=None):
    """Gunluk maas. ad yoksa herkesin; ad varsa yalniz o beynin."""
    if type(miktar) is not int or not 0 <= miktar <= 10**9: raise ValueError("Maaş 0 ile 1 milyar arası tam sayı olmalı.")
    if ad is None:
        for y in (veri / "beyin").glob("*.json"): hesap(veri, "" if y.stem == TUTAN else y.stem)   # eski gunler eski maasla
        return _yaz(veri / "maas.json", {"gunluk": miktar})
    h = hesap(veri, ad)
    h["ozel"] = miktar
    _kaydet(veri, ad, h)


def soru_hazirla(veri, ad, soru, beyinle):
    """Havuza gidecek metin. Uyenin bakiyesi yoksa ya da beyni kurulmamissa ValueError."""
    h = hesap(veri, ad)
    if ad and h["bakiye"] <= 0: raise ValueError("Beyninin bakiyesi bitti; maaş yarın yatar.")
    if not beyinle: return soru
    if not h["yonerge"]: raise ValueError('Beynin kurulu değil: havuz.py beyin kur "yönerge"')
    return f"{h['yonerge']}\n\n{soru}"


def isle(veri, yapan, cihaz, isteyen, saniye, bildirilen=None, giden=None, gelen="", dus=True):
    """Biten isi deftere yazar, token sayisini dondurur. giden=None: yapay zeka isi degil, token 0.
    Sayiyi isi yapan cihaz bildirir: metnin boyunu asamaz. Bildirmezse tahmin edilir ve isaretlenir."""
    n, tahmin = 0, False
    if giden is not None:
        ust = len(giden) + len(gelen) + 256
        tahmin = not (type(bildirilen) is int and bildirilen > 0)
        n = (len(giden) + len(gelen)) // 4 + 1 if tahmin else min(bildirilen, ust)
    with _kilit(veri):
        if isteyen and dus: _hesap(veri, isteyen)   # once bugunun maasi
        _ekle(veri, {"tur": "is", "kimlik": secrets.token_hex(8), "an": time.time() - saniye, "yapan": yapan,
                     "cihaz": cihaz or "bilinmiyor", "isteyen": isteyen or TUTAN_ADI, "sure_sn": saniye,
                     "miktar": n, "dus": bool(isteyen and dus), "tahmin": tahmin})
    return n


def sil(veri, ad):
    """Uye cikinca beyni de gider: ayni adi alan baskasi yonergeyi gormesin. Bakiyesi havuza doner."""
    with _kilit(veri):
        t = toplam(olaylar(veri))
        if ad in t["gun"]: _ekle(veri, {"tur": "cikis", "an": time.time(), "kimden": ad, "miktar": t["bakiye"].get(ad, 0)})
        (veri / "beyin" / f"{ad}.json").unlink(missing_ok=True)


def liste(veri=ASIL):
    """Ekran icin: ad, maas, bakiye (tutanda None: sinirsiz). Yonerge verilmez; dosya yazilmaz."""
    t, L = toplam(olaylar(veri)), []
    for y in sorted((veri / "beyin").glob("*.json")):
        h = _oku(y, None)
        if not h: continue
        if y.stem == TUTAN:
            L.append({"ad": TUTAN_ADI, "maas": 0, "bakiye": None, "kurulu": bool(h["yonerge"])})
            continue
        m = _genel(veri) if h.get("ozel") is None else h["ozel"]
        odeme = _odenecek(t, y.stem, m)
        L.append({"ad": y.stem, "maas": m, "bakiye": t["bakiye"].get(y.stem, 0) + (odeme[0] if odeme else 0), "kurulu": bool(h["yonerge"])})
    return L


def ozet(veri=ASIL):
    """Defterin toplamlari ve saglamasi."""
    t = toplam(olaylar(veri))
    uyelerde = sum(t["bakiye"].values())
    return {"basilan": t["basilan"], "geri": t["geri"], "uyelerde": uyelerde, "tutuyor": uyelerde + t["geri"] == t["basilan"]}
