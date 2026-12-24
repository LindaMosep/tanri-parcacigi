#!/usr/bin/env python3
"""Sahibin Kai ile sohbeti ve sorulari tek derlemede. Kai defterlerini yalniz okur.
python3 -I derle.py     moduller/derleme/ altina sohbet.md ve sorular.md yazar"""
import datetime, json, os
from pathlib import Path

KOK = Path(__file__).resolve().parent
KAYNAK = KOK.parent / "kai-birlesim/veri"
DEPO = KOK / "moduller" / "derleme"
PARCA = 700_000   # bir ag yanitindaki en cok bayt

def oku(yol):
    """Bozuk ya da yarim satir atlanir."""
    L = []
    if not (KAYNAK / yol).is_file(): return L
    for s in (KAYNAK / yol).read_text(errors="replace").split("\n"):
        try: k = json.loads(s)
        except ValueError: continue
        if isinstance(k, dict): L.append(k)
    return L

def an(k):
    return datetime.datetime.fromtimestamp(float(k["t"])).astimezone().isoformat(timespec="seconds")

def sohbet_kayitlari():
    """Sahibin sozleri ve Kai'nin yazdiklari, eskiden yeniye. Deneme ve baska kisi girmez."""
    L = [{"t": k["t"], "kim": "sahip", "tur": "soz", "metin": k["ham"]} for k in oku("defter.jsonl")
         if k.get("olay") == "ham" and k.get("soyleyen") == "sahip" and k.get("yazan") != "baska-kisi"]
    L += [{"t": k["t"], "kim": "Kai", "tur": k["tur"], "metin": k["metin"]} for k in oku("merkez/cevap.jsonl")
          if k.get("kisi") in ("sahip", None)]
    return [{"zaman": an(k), "kim": k["kim"], "tur": k["tur"], "metin": k["metin"]}
            for k in sorted(L, key=lambda k: float(k["t"]))]

def soru_kayitlari():
    """Iscilerin sahibe sordugu sorular ve sahibin sordugu sorular, cevabiyla."""
    sozler = {k["no"]: k for k in oku("defter.jsonl") if k.get("olay") == "ham"}
    cevaplar = {k["soz_no"]: k["metin"] for k in oku("merkez/cevap.jsonl") if k.get("soz_no")}
    L, acik = [], {}   # acik: is no -> cevap bekleyen soru
    for k in oku("merkez/kuyruk.jsonl"):
        n, durum = k.get("is"), k.get("durum")
        if k.get("olay") == "is" and k.get("tur") == "soru":
            s = sozler.get(k.get("soz_no"), {})
            if s.get("soyleyen") == "sahip" and s.get("yazan") != "baska-kisi":
                L.append({"t": k["t"], "soran": "sahip", "soru": s["ham"], "cevap": cevaplar.get(k["soz_no"])})
        elif durum == "soru":
            acik[n] = {"t": k["t"], "soran": "Kai", "soru": k["metin"], "cevap": None}
            L.append(acik[n])
        elif durum == "cevaplandi" and n in acik:
            acik.pop(n)["cevap"] = k["metin"]
    return [{"zaman": an(k), "soran": k["soran"], "soru": k["soru"], "cevap": k["cevap"]}
            for k in sorted(L, key=lambda k: float(k["t"]))]

def parca(L, istek):
    """Istek: {"ara": metin, "gun": "YYYY-AA-GG", "bas": sira}. Yanit sigmazsa "sonraki" ile surer."""
    if isinstance(istek, str): istek = json.loads(istek) if istek.startswith("{") else {"ara": istek}
    istek = istek or {}
    ara, gun = str(istek.get("ara", "")).casefold(), str(istek.get("gun", ""))
    L = [k for k in L if k["zaman"].startswith(gun)
         and (not ara or any(ara in str(k.get(a) or "").casefold() for a in ("metin", "soru", "cevap")))]
    bas, secilen, boy = max(0, int(istek.get("bas", 0))), [], 0
    for k in L[bas:]:
        boy += len(json.dumps(k))
        if secilen and boy > PARCA: break
        secilen.append(k)
    son = bas + len(secilen)
    return {"toplam": len(L), "kayit": secilen, "sonraki": son if son < len(L) else None}

def sohbet(istek=None):
    return parca(sohbet_kayitlari(), istek)

def sorular(istek=None):
    return parca(soru_kayitlari(), istek)

def yaz():
    """Derlemeyi dosyaya yazar; yalniz sahibi okuyabilir."""
    os.umask(0o077)
    DEPO.mkdir(parents=True, exist_ok=True)
    an_ = lambda k: k["zaman"][:16].replace("T", " ")
    S, Q = sohbet_kayitlari(), soru_kayitlari()
    (DEPO / "sohbet.md").write_text("# Sohbet\n" + "".join(f"\n**{k['kim']}** · {an_(k)}\n\n{k['metin']}\n" for k in S))
    (DEPO / "sorular.md").write_text("# Sorular\n" + "".join(
        f"\n## {an_(k)} · {k['soran']} sordu\n\n{k['soru']}\n\n**Cevap:** {k['cevap'] or 'yok'}\n" for k in Q))
    return len(S), len(Q)

if __name__ == "__main__":
    s, q = yaz()
    print(f"{s} sohbet satırı, {q} soru: {DEPO}")
