#!/usr/bin/env python3
"""Codec'ler: gelen sinyali modullerin isleyebilecegi ortak kayda cevirir: {"tur", "metin"}.
Her codec'in sozlugu matriste yayinlanir; yalniz ceviri ekibinin imzasi tutan sozluk kullanilir.
python3 -I codec.py imzala | liste"""
import json, os, sys, unicodedata
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

VERI = Path(os.environ.get("AG_VERI", Path(__file__).resolve().parent / "veri")) / "codec"
EKIP = "Çeviri motoru ekibi"
# alan: kayittaki "metin" hangi kaynak alandan okunur; None ise sinyalin kendisi metindir.
SOZLUK = {
    "yazi": {"surum": 1, "tur": "yazı", "alan": None},
    "olay": {"surum": 1, "tur": "olay", "alan": "metin"},
    "kumanda": {"surum": 1, "tur": "kumanda", "alan": "ne"},
}


def _govde(ad, s):
    return json.dumps([EKIP, ad, s], ensure_ascii=False, sort_keys=True).encode()


def imzala():
    VERI.mkdir(parents=True, exist_ok=True, mode=0o700)
    y = VERI / "ekip.anahtar"
    if not y.exists():
        with open(os.open(y, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
            f.write(Ed25519PrivateKey.generate().private_bytes_raw())
    a = Ed25519PrivateKey.from_private_bytes(y.read_bytes())
    (VERI / "ekip.acik").write_text(a.public_key().public_bytes_raw().hex())
    L = {ad: {"sozluk": s, "imzalayan": EKIP, "imza": a.sign(_govde(ad, s)).hex()} for ad, s in SOZLUK.items()}
    (VERI / "sozlukler.json").write_text(json.dumps(L, ensure_ascii=False))


def liste(veri=None):
    """Matriste yayinlanan sozlukler. Imzasi tutmayan yayinlanmaz."""
    try:
        acik = Ed25519PublicKey.from_public_bytes(bytes.fromhex((VERI / "ekip.acik").read_text()))
        L = json.loads((VERI / "sozlukler.json").read_text())
    except (OSError, ValueError):
        return {}
    cik = {}
    for ad, k in L.items():
        try:
            acik.verify(bytes.fromhex(k["imza"]), _govde(ad, k["sozluk"]))
            cik[ad] = k
        except Exception:
            pass
    return cik


def coz(ad, ham):
    """Ham bayti ortak kayda cevirir. Imzali sozlugu olmayan sinyal cozulmez."""
    k = liste().get(ad)
    if not k:
        raise ValueError("imzalı sözlük yok")
    s = k["sozluk"]
    metin = ham.decode("utf-8")
    if s["alan"]:
        metin = str(json.loads(metin)[s["alan"]])
    return {"tur": s["tur"], "metin": unicodedata.normalize("NFC", metin)}


if __name__ == "__main__":
    if sys.argv[1:] == ["imzala"]:
        imzala()
    elif sys.argv[1:] != ["liste"]:
        sys.exit(__doc__)
    print(json.dumps(liste(), ensure_ascii=False, indent=1))
