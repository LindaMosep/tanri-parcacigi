#!/usr/bin/env python3
"""Is skorlari: her isin matristeki baglari, actigi olasilik bulutu, genislettigi hub'lar; cikti/maliyet.
python3 -I skor.py          hesaplar, veri/skor.html yazar, ozeti basar
Yalniz okur: is kuyrugu, Claude oturum kayitlari, projelerin git gecmisi."""
import datetime, html, json, math, re, subprocess
from pathlib import Path

KOK = Path(__file__).resolve().parent
PROJELER = KOK.parent
KUYRUK = PROJELER / "kai-birlesim/veri/merkez/kuyruk.jsonl"
OTURUM = Path.home() / ".claude/projects"
# Agirliklar bizim secimimiz. Maliyet: token turlerinin goreli bedeli (para degil).
BEDEL = {"input_tokens": 20, "cache_creation_input_tokens": 25, "cache_read_input_tokens": 2, "output_tokens": 100}
PAY = 20   # agirliklar yirmide bir birimiyle tam sayi: toplamda yuvarlama kaymasi olmaz
AGIRLIK = {"yeni": 3, "bag": 2, "bulut": 2, "dosya": 1}
EK = "\n(Sahip bu işin başlamasına evet dedi.)"
COMMIT = re.compile(r"\bgit\b[^\n;&|]*\bcommit\b")
# Komutla yazilan dosya: cat > yol, tee yol.
YAZ = re.compile(r"(?:\bcat\s*>>?|\btee(?:\s+-a)?)\s*([~/\w.-]+\.\w+)")

def satirlar(yol):
    try:
        with open(yol, encoding="utf-8", errors="replace") as f:
            for s in f:
                try: yield json.loads(s)
                except ValueError: pass
    except OSError: return

def isler(yol=KUYRUK):
    h = {}
    for v in satirlar(yol):
        if v.get("olay") == "is": h[v["is"]] = {"no": v["is"], "ozet": v.get("ozet", ""), "durum": v.get("durum"), "t": v.get("t", 0)}
        elif v.get("olay") == "durum" and v.get("is") in h and v.get("durum") != "not": h[v["is"]]["durum"] = v["durum"]
    return h

def commitler():
    """(zaman, dosyalar) listesi: Projects altindaki butun git depolari."""
    c = []
    for d in PROJELER.iterdir():
        if not (d / ".git").is_dir(): continue
        r = subprocess.run(["git", "-C", str(d), "log", "--all", "--name-only", "--format=@%ct"], capture_output=True, text=True)
        for s in r.stdout.splitlines():
            if s.startswith("@"): c.append((int(s[1:]), set()))
            elif s and c: c[-1][1].add(f"{d.name}/{s}")
    return c

def saniye(o):
    try: return datetime.datetime.fromisoformat(o["timestamp"].replace("Z", "+00:00")).timestamp()
    except (KeyError, ValueError): return None

def proje_yolu(yol):
    """Projects altindaki dosya 'proje/yol' olur; disindakiler sayilmaz."""
    try: p = Path(yol).relative_to(PROJELER)
    except ValueError: return None
    return str(p) if len(p.parts) > 1 and "veri" not in p.parts and "__pycache__" not in p.parts else None

def oturum_oku(yol, commit):
    """Bir oturum kaydi: ilk soz, degisen dosyalar, agirlikli token. Yardimci ajanlar da sayilir."""
    ilk, dosya, kullanim, bekleyen = None, set(), {}, {}
    for f in [yol, *sorted((yol.with_suffix("") / "subagents").glob("**/*.jsonl"))]:
        for o in satirlar(f):
            m = o.get("message") or {}
            ic = m.get("content")
            if o.get("type") == "user" and ilk is None and f == yol and isinstance(ic, str): ilk = ic
            if o.get("type") == "assistant" and m.get("usage"):
                kullanim[m.get("id")] = m["usage"]   # ayni ileti parca parca yazilir: son hali sayilir
            for b in ic if isinstance(ic, list) else []:
                if not isinstance(b, dict): continue
                if b.get("type") == "tool_use":
                    i = b.get("input") or {}
                    k = i.get("command") or ""
                    yollar = [i.get("file_path")] if b.get("name") in ("Edit", "Write", "NotebookEdit") else YAZ.findall(k)
                    for y in filter(None, yollar):
                        y = proje_yolu(str(Path(y).expanduser()))
                        if y: dosya.add(y)
                    if COMMIT.search(k): bekleyen[b.get("id")] = saniye(o)
                elif b.get("type") == "tool_result":
                    bas, son = bekleyen.pop(b.get("tool_use_id"), None), saniye(o)
                    if bas and son and not b.get("is_error"):   # komut surerken atilan commit bu isindir
                        for an, adlar in commit:
                            if int(bas) <= an <= son: dosya |= {a for a in adlar if proje_yolu(PROJELER / a)}
    bedel = sum((u.get(a) or 0) * k for u in kullanim.values() for a, k in BEDEL.items())
    return ilk, dosya, bedel

def topla():
    """is no -> kayit, dosyalari ve maliyetiyle. Is, oturumun ilk sozunden taninir."""
    h, commit = isler(), commitler()
    sozden = {}
    for n, v in sorted(h.items()):
        v["dosya"], v["bedel"] = set(), 0
        sozden.setdefault(v["ozet"].strip(), []).append(v)
    for f in OTURUM.glob("*/*.jsonl"):
        ilk = next((o["message"]["content"] for o in satirlar(f)
                    if o.get("type") == "user" and isinstance((o.get("message") or {}).get("content"), str)), None)
        adaylar = sozden.get((ilk or "").replace(EK, "").strip())
        if not adaylar: continue
        # Ayni metinli iki is varsa oturum, kendisinden once acilan son ise yazilir.
        try: an = datetime.datetime.fromisoformat(next(o["timestamp"] for o in satirlar(f) if o.get("timestamp")).replace("Z", "+00:00")).timestamp()
        except (StopIteration, ValueError): an = 0
        v = ([a for a in adaylar if a["t"] <= an] or adaylar)[-1]
        _, dosya, bedel = oturum_oku(f, commit)
        v["dosya"] |= dosya; v["bedel"] += bedel
    return h

def puanla(h):
    """Saf hesap. h: no -> {dosya:set, bedel:float, durum}. Sira: is numarasi."""
    dokunan = {}
    for n in sorted(h):
        for d in h[n]["dosya"]: dokunan.setdefault(d, []).append(n)
    # p: bir dosyaya sonradan baska bir isin de dokunma orani (gozlenen).
    p = sum(len(L) > 1 for L in dokunan.values()) / len(dokunan) if dokunan else 0.0
    komsu = {n: {m for d in v["dosya"] for m in dokunan[d] if m != n} for n, v in h.items()}
    S = []
    for n in sorted(h):
        v = h[n]
        yeni = [d for d in v["dosya"] if dokunan[d][0] == n]
        dogrudan = {m for m in komsu[n] if m > n}
        ikinci = {k for m in dogrudan for k in komsu[m] if k > m} - dogrudan - {n}
        bos = sum(dokunan[d][-1] == n for d in v["dosya"])
        bulut = len(dogrudan) + 0.5 * len(ikinci) + p * bos
        hub = {}
        for d in v["dosya"]:
            a = d.split("/")[0]; hub.setdefault(a, [0, 0]); hub[a][0] += 1; hub[a][1] += d in yeni
        olcu = {"yeni": len(yeni), "bag": len(komsu[n]), "bulut": bulut, "dosya": len(v["dosya"])}
        cikti = sum(k * math.log2(1 + olcu[a]) for a, k in AGIRLIK.items())
        neden = ("sürüyor" if v.get("durum") not in ("bitti", "hata") else "yarıda kaldı" if v["durum"] == "hata"
                 else "maliyet kaydı yok" if not v["bedel"] else "dosya izi yok" if not v["dosya"] else None)
        S.append({"no": n, "bag": sorted(komsu[n]), "bulut": round(bulut, 1), "ikinci": len(ikinci),
                  "hub": {a: {"dosya": x, "yeni": y} for a, (x, y) in sorted(hub.items())},
                  "yeni": len(yeni), "dosya": len(v["dosya"]), "cikti": round(cikti, 1),
                  "maliyet": round(v["bedel"] / PAY / 1e6, 2), "agirlikli": v["bedel"], "skor": None, "neden": neden})
    # Skor: cikti/maliyet oranina gore sira yuzdesi (0-100).
    oran = {s["no"]: s["cikti"] / max(s["agirlikli"] / PAY / 1e6, 0.05) for s in S if not s["neden"]}
    for s in S:
        if s["no"] in oran:
            x = oran[s["no"]]; alt = sum(y < x for y in oran.values()); es = sum(y == x for y in oran.values()) - 1
            s["skor"] = round(100 * (alt + es / 2) / (len(oran) - 1)) if len(oran) > 1 else 50
    return S, round(p, 2)

SAYFA = """<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>İş skorları</title><style>
body{margin:0 auto;max-width:60ch;padding:20px;background:#02030a;color:#eef2ff;font:20px/1.45 Lexend,system-ui,sans-serif}
p,dd{color:#aab4d4;margin:0}h1{font-size:28px}article{border-top:1px solid #4a63c8;padding:14px 0}
h2{font-size:20px;margin:0}b{color:#6fd3ff}summary{cursor:pointer;min-height:44px;padding-top:8px}
@media(max-width:600px){body{font-size:17px}}</style>
<h1>İş skorları</h1>"""

def yaz_sayfa(h, S, p):
    e = html.escape
    puanli = sorted((s for s in S if s["skor"] is not None), key=lambda s: -s["skor"])
    B = [SAYFA, f"<p><b>{len(puanli)} iş puanlandı</b>, {len(S) - len(puanli)} iş puanlanmadı.</p>",
         "<p>Skor 100: harcadığına göre en çok iz bırakan iş.</p><p>İşin doğruluğunu ya da değerini ölçmez.</p>"]
    for s in puanli:
        hub = ", ".join(f"{a} ({v['dosya']} dosya, {v['yeni']} yeni)" for a, v in s["hub"].items())
        B.append(f"<article><h2><b>{s['skor']}</b> · {e(h[s['no']]['ozet'][:90])}</h2>"
                 f"<p>Bağ: {len(s['bag'])} iş. Bulut: {s['bulut']}. Maliyet: {s['maliyet']} milyon birim.</p>"
                 f"<details><summary>Ayrıntı</summary><p>İş {s['no']}. Çıktı puanı {s['cikti']}.</p>"
                 f"<p>Genişlettiği hub: {e(hub)}.</p><p>Bağlı işler: {', '.join(map(str, s['bag'])) or 'yok'}.</p></details></article>")
    for neden in sorted({s["neden"] for s in S if s["neden"]}):
        B.append(f"<p>Puanlanmadı, {neden}: {sum(s['neden'] == neden for s in S)} iş.</p>")
    B.append(f"<p>Bir dosyaya başka işin de dokunma oranı: {p}.</p>")
    (KOK / "veri").mkdir(exist_ok=True)
    (KOK / "veri/skor.html").write_text("".join(B))

def hesapla():
    h = topla()
    S, p = puanla(h)
    yaz_sayfa(h, S, p)
    return h, S, p

def liste(_=None):
    """Agdan istenen ozet: yalniz sayilar ve proje adlari; isin metni gitmez."""
    S = hesapla()[1]
    return [{**{a: s[a] for a in ("no", "skor", "neden", "cikti", "maliyet", "bulut", "yeni", "dosya")},
             "bag": len(s["bag"]), "hub": list(s["hub"])} for s in S]

if __name__ == "__main__":
    h, S, p = hesapla()
    for s in sorted((s for s in S if s["skor"] is not None), key=lambda s: -s["skor"]):
        print(s["skor"], s["no"], "bag", len(s["bag"]), "bulut", s["bulut"], "yeni", s["yeni"], "maliyet", s["maliyet"], ",".join(s["hub"]))
    print({n: sum(s["neden"] == n for s in S) for n in {s["neden"] for s in S}}, "p =", p, KOK / "veri/skor.html")
