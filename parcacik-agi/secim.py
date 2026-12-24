"""Sisteme hangi dis yapay zekalar eklenecek: oylamayla. Tek kisinin oyu sonucu degistirmez.

Sonuc yalniz onay listesidir; baglanti, anahtar ya da abonelik acmaz. Sahibin sozlerinin
kime gidebilecegi de oylanmaz (kai dis_ai: yalniz Claude)."""
import hashlib, json, os, re
from pathlib import Path

VERI = Path(os.environ.get("HAVUZ_VERI", Path(__file__).resolve().parent / "veri" / "havuz"))
VARSAYILAN = {"claude": "Claude", "chatgpt": "ChatGPT", "gemini": "Gemini"}   # en iyiler: ekli gelir
ADAYLAR = {"grok": "Grok", "deepseek": "DeepSeek", "mistral": "Mistral", "qwen": "Qwen", "kimi": "Kimi", "llama": "Llama"}
EN_AZ = 2          # bir karari degistirmek icin ayni yonde en az bu kadar oy
EN_COK_ADAY = 50

def _oku(yol, yoksa):
    try: return json.loads(yol.read_text(encoding="utf-8"))
    except FileNotFoundError: return yoksa

def _secmenler(veri):
    """Bugun oy hakki olanlar (kimlik ozetleri): uyeler ve havuzu tutan. Cikan uyenin oyu sayilmaz."""
    s = {_oku(p, {}).get("ozet") for p in (veri / "uye").glob("*.json")}
    y = veri / "yonetici"
    if y.exists(): s.add(hashlib.sha256(y.read_bytes()).hexdigest())
    return s - {None}

def sonuc(veri=None):
    """[{kimlik, ad, evet, hayir, ekli, varsayilan}]. Cogunluk ve en az EN_AZ oy yoksa varsayilan kalir."""
    veri = veri or VERI
    oylar, secmen = _oku(veri / "oy.json", {}), _secmenler(veri)
    gecerli = [v for k, v in oylar.items() if k in secmen]
    adlar = {**VARSAYILAN, **ADAYLAR}
    for v in gecerli:
        for k in v: adlar.setdefault(k, k)
    L = []
    for k, ad in adlar.items():
        e, h = sum(v.get(k) is True for v in gecerli), sum(v.get(k) is False for v in gecerli)
        v = k in VARSAYILAN
        ekli = not (h >= EN_AZ and h > e) if v else (e >= EN_AZ and e > h)
        L.append({"kimlik": k, "ad": ad, "evet": e, "hayir": h, "ekli": ekli, "varsayilan": v})
    return L

def onayli(veri=None):
    """Sisteme eklenebilecek yapay zekalarin kimlikleri."""
    return [s["kimlik"] for s in sonuc(veri) if s["ekli"]]

def oy_ver(secmen, yz, evet, veri=None):
    """secmen: kimlik ozeti. Kisi basina yz basina tek oy; yeniden verilen oy eskisinin yerine gecer.
    evet=None oyu geri alir. Cagiran tek kilit altinda cagirmali."""
    veri = veri or VERI
    if not (isinstance(yz, str) and re.fullmatch(r"[a-z0-9-]{2,24}", yz)):
        raise ValueError("Yapay zekâ adı: küçük harf, rakam, tire.")
    if evet not in (True, False, None): raise ValueError("Oy evet, hayır ya da geri olmalı.")
    if secmen not in _secmenler(veri): raise ValueError("Oy hakkın yok.")
    yol = veri / "oy.json"
    oylar = {k: v for k, v in _oku(yol, {}).items() if k in _secmenler(veri)}
    bilinen = set(VARSAYILAN) | set(ADAYLAR) | {k for v in oylar.values() for k in v}
    if yz not in bilinen and len(bilinen) >= EN_COK_ADAY: raise ValueError("Aday sınırı doldu.")
    benim = oylar.setdefault(secmen, {})
    if evet is None: benim.pop(yz, None)
    else: benim[yz] = evet
    g = yol.with_name(yol.name + ".yeni")
    with os.fdopen(os.open(g, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(oylar, f)
    os.replace(g, yol)
