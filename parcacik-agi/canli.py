#!/usr/bin/env python3
"""Canlı yayını ağda verir, izler ve yayar. Yayın: ../yayin-aksam (ag hedefi).
İzlemek: python3 -I canli.py BEN YAYINCI | ffplay -
         İzleyen, aldığı parçaları öteki üyelere de aktarır (--aktarma-yok ile kapanır).
Başlık:  python3 -I canli.py baslik BEN "Akşam yayını" [etiket,etiket]
Parçaları yayıncı imzalar; aktaran değiştiremez, izni olmayana veremez."""
import base64, hashlib, json, os, sys, time
from pathlib import Path
from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization

KLASOR = Path("~/.cache/kai-ag-yayin").expanduser()
AKTARIM = Path("~/.cache/kai-ag-aktarim").expanduser()   # AKTARIM/<aktaran>/<yayıncı>/
BAYAT = 10    # sn; bundan eski parça varsa yayın yok sayılır
ESKI = 60     # sn; imzası bundan eski parça kabul edilmez (tekrar oynatmaya karşı)
SAKLA = 24    # aktaranın elde tuttuğu parça
ALANLAR = ("yayinci", "no", "ozet", "an", "gorunurluk", "baslik", "etiket")


def gorunurluk():
    """Yayıncının seçimi. Dosya yoksa bütün üyeler; okunamıyorsa hiç kimse."""
    try:
        g = json.loads((KLASOR / "gorunurluk.json").read_text())
        return {"tur": str(g["tur"]), "hublar": list(g.get("hublar", []))}
    except FileNotFoundError:   # görünürlük yazmayan yayın hattı
        return {"tur": "herkes", "hublar": []}
    except (OSError, ValueError, KeyError, TypeError):
        return {"tur": "ozel", "hublar": []}


def izinli(g, uye):
    try: return g["tur"] == "herkes" or (g["tur"] == "hub" and bool(set(g["hublar"]) & set(uye.get("hublar", []))))
    except (KeyError, TypeError): return False


def gorur(uye):
    return izinli(gorunurluk(), uye)


def tanim():
    try:
        t = json.loads((KLASOR / "tanim.json").read_text())
        return t if isinstance(t, dict) else {}
    except (OSError, ValueError): return {}


def nolar(klasor):
    return sorted(int(f.stem) for f in klasor.glob("*.ts") if f.stem.isdigit())


def al(v, klasor=None):
    """v: izleyicinin son aldığı parça numarası (ilk istekte boş). Sıradaki parçayı döner."""
    klasor = klasor or KLASOR
    try:
        L = nolar(klasor)
        if not L or time.time() - (klasor / f"{L[-1]}.ts").stat().st_mtime > BAYAT:
            return {"yayin": False}
        try: son = int(v)
        except (TypeError, ValueError): son = None
        if son is None or son > L[-1] or son < L[0] - 1:   # yeni izleyici, yeni yayın ya da geride kalan
            no = L[max(0, len(L) - 3)]
        elif son == L[-1]:
            return {"yayin": True, "no": son, "veri": ""}
        else:
            no = next(n for n in L if n > son)   # aktaranda boşluk olabilir
        return {"yayin": True, "no": no, "veri": base64.b64encode((klasor / f"{no}.ts").read_bytes()).decode()}
    except OSError:   # parça o anda silindi ya da yayın kapandı
        return {"yayin": False}


def govde(b):
    return json.dumps({a: b[a] for a in ALANLAR}, sort_keys=True).encode()


def belge(veri_yolu, ad, no, ham, an):
    """Yayıncının parça imzası: kim, hangi parça, ne zaman, kimler görebilir."""
    t = tanim()
    b = {"yayinci": ad, "no": no, "ozet": hashlib.sha256(ham).hexdigest(), "an": an, "gorunurluk": gorunurluk(),
         "baslik": str(t.get("baslik", ""))[:80], "etiket": [str(x)[:40] for x in t.get("etiket", [])][:10]}
    anahtar = serialization.load_pem_private_key((Path(veri_yolu) / "anahtar" / ad / "anahtar.pem").read_bytes(), None)
    return {**b, "imza": base64.b64encode(anahtar.sign(govde(b))).decode()}


def gecerli(b, uyeler, yayinci):
    """İmza yayıncının matristeki kimliğiyle tutuyor ve taze mi."""
    try:
        if b["yayinci"] != yayinci or abs(time.time() - b["an"]) > ESKI: return False
        k = x509.load_pem_x509_certificate(uyeler[yayinci]["kimlik"].encode()).public_key()
        k.verify(base64.b64decode(b["imza"]), govde(b))
        return True
    except (InvalidSignature, KeyError, TypeError, ValueError): return False


def son_belge(klasor):
    """Aktarılan yayının en yeni imzası; akış durduysa None."""
    try:
        n = nolar(klasor)[-1]
        if time.time() - (klasor / f"{n}.ts").stat().st_mtime > BAYAT: return None
        return json.loads((klasor / f"{n}.json").read_text())
    except (IndexError, OSError, ValueError): return None


def ver(veri_yolu, uyeler, ben, asker, istek):
    """Sorulan parçacıkta çalışır. istek: son parça no, ya da {"yayinci", "son"}.
    Kendi yayını ya da aktardığı yayın; izni olmayana "yayın yok"."""
    uye, yok = uyeler.get(asker, {}), {"yayin": False}
    yayinci, son = (istek.get("yayinci", ben), istek.get("son")) if isinstance(istek, dict) else (ben, istek)
    if yayinci == ben:
        if tanim().get("kim", ben) != ben or not gorur(uye): return yok
        c = al(son)
        if c.get("veri"):
            try: an = (KLASOR / f"{c['no']}.ts").stat().st_mtime
            except OSError: return yok
            c["belge"] = belge(veri_yolu, ben, c["no"], base64.b64decode(c["veri"]), an)
        return c
    if yayinci not in uyeler: return yok   # yalnız matristeki adlar yol olur
    k = AKTARIM / ben / yayinci
    b = son_belge(k)
    if not b or not izinli(b.get("gorunurluk"), uye): return yok
    c = al(son, k)
    if c.get("veri"):
        try: c["belge"] = json.loads((k / f"{c['no']}.json").read_text())
        except (OSError, ValueError): return yok
    return c


def yayinlar(veri_yolu, uyeler, ben, asker):
    """Bu parçacıktan şu an alınabilen ve soranın görebildiği yayınların imzalı belgeleri."""
    uye, L = uyeler.get(asker, {}), []
    if tanim().get("kim", ben) == ben and gorur(uye) and al(None).get("yayin"):
        n = nolar(KLASOR)[-1]
        try: L.append(belge(veri_yolu, ben, n, (KLASOR / f"{n}.ts").read_bytes(), (KLASOR / f"{n}.ts").stat().st_mtime))
        except OSError: pass
    for k in (AKTARIM / ben).glob("*"):
        b = son_belge(k)
        if b and izinli(b.get("gorunurluk"), uye): L.append(b)
    return L


def sakla(klasor, b, ham):
    """Aktarılacak parçayı yazar; eskileri siler."""
    klasor.mkdir(parents=True, exist_ok=True, mode=0o700)
    L = nolar(klasor)
    if L and b["no"] <= L[-1]: temizle(klasor); L = []   # yayın baştan başladı
    (klasor / f"{b['no']}.json").write_text(json.dumps(b))
    (klasor / "yeni").write_bytes(ham); os.replace(klasor / "yeni", klasor / f"{b['no']}.ts")
    for n in (L + [b["no"]])[:-SAKLA]:
        for u in ("ts", "json"): (klasor / f"{n}.{u}").unlink(missing_ok=True)


def temizle(klasor):
    for f in klasor.glob("*"):
        if f.suffix in (".ts", ".json") or f.name == "yeni": f.unlink(missing_ok=True)


def izle(ben, yayinci, aktar=True, cikis=None):
    """Önce yayıncıdan alır; ulaşamazsa (kapalı ağ yolu, dolu yayıncı) aktaran üyelerden."""
    import ag
    cikis = cikis or sys.stdout.buffer
    klasor, no, kaynak, yeni = AKTARIM / ben / yayinci, None, yayinci, time.time()
    def sor(h):
        v = no if h == yayinci else {"yayinci": yayinci, "son": no}
        try: c = ag.sor(ben, h, {"tur": "is", "is": "yayin-al", "veri": v})
        except (OSError, ValueError, KeyError): return None
        if not isinstance(c, dict) or not c.get("yayin"): return c if h == yayinci else None
        if c.get("veri"):
            ham, b = base64.b64decode(c["veri"]), c.get("belge")
            if b is None and h == yayinci: return c   # imza yazmayan eski yayıncı: izlenir, aktarılmaz
            if not gecerli(b, ag.uyeler(), yayinci) or b["no"] != c["no"] or b["ozet"] != hashlib.sha256(ham).hexdigest():
                return None
        return c
    try:
        while True:
            c = sor(kaynak)
            if c is None or (kaynak != yayinci and time.time() - yeni > BAYAT / 2):
                for h in [yayinci] + [x for x in ag.uyeler() if x not in (ben, yayinci, kaynak)]:
                    d = sor(h)
                    if d and d.get("yayin") and (d.get("veri") or h == yayinci): c, kaynak, yeni = d, h, time.time(); break
                    if h == yayinci and d is not None: c = d; break   # yayıncı "yok" dediyse aranmaz
            if not c or not c.get("yayin") or time.time() - yeni > BAYAT:
                print("yayın yok", file=sys.stderr); return
            if c["veri"]:
                ham, yeni = base64.b64decode(c["veri"]), time.time()
                cikis.write(ham); cikis.flush()
                if aktar and c.get("belge"): sakla(klasor, c["belge"], ham)
            else: time.sleep(.3)
            no = c["no"]
    finally:
        temizle(klasor)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    a = sys.argv[1:]
    if a[:1] == ["baslik"] and len(a) in (3, 4):
        import ag
        if a[1] not in ag.uyeler(): raise SystemExit(f"{a[1]} matriste yok.")
        KLASOR.mkdir(parents=True, exist_ok=True, mode=0o700)
        (KLASOR / "tanim.json").write_text(json.dumps(
            {"kim": a[1], "baslik": a[2], "etiket": [x for x in (a[3].split(",") if a[3:] else []) if x]}, ensure_ascii=False))
        raise SystemExit(0)
    aktar = "--aktarma-yok" not in a
    a = [x for x in a if x != "--aktarma-yok"]
    if len(a) != 2: raise SystemExit(__doc__)
    try: izle(*a, aktar)
    except (KeyboardInterrupt, BrokenPipeError): pass
    except (OSError, ValueError, KeyError) as h: raise SystemExit(f"Yayın alınamadı: {h}")
