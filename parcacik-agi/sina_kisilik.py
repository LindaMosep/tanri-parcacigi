#!/usr/bin/env python3
"""python3 -I sina_kisilik.py"""
import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kisilik as K

with tempfile.TemporaryDirectory() as k:
    K.DEPO = Path(k)
    for ad in ("a", "b"):
        K.ekle(ad, "alan", "Python")
    K.ekle("a", "zevk", "Caz"); K.ekle("b", "zevk", "caz"); K.ekle("b", "zevk", "rock")
    K.ekle("a", "yaşantı", "gizli şey")
    assert K.al("a") == {} and K.sozler("a") == []                    # kapalı başlar
    for ad in ("a", "b"): K.ac(ad, "alan"); K.ac(ad, "zevk")
    assert K.sozler("a") == ["caz", "python"], K.sozler("a")
    assert "gizli" not in str(K.al("a"))                              # yaşantı kapalı
    K.cikar("a", "zevk", "caz"); K.ekle("a", "zevk", "caz", "kaynak")
    assert K.al("a")["zevk"] == []                                    # çıkarılan geri gelmez
    K.ekle("a", "zevk", "caz"); assert K.al("a")["zevk"] == ["caz"]
    K.ac("a", "zevk", False); assert "zevk" not in K.al("a")
    K.yon_ac_yeni("a", "Duygular", "n*1_"); K.yerlestir("a", "zevk", "caz", "duygular")
    assert "yonler" not in K.al("a") and "n*1_" not in str(K.al("a"))     # yön kapalı başlar
    K.yon_ac("a", "duygular")
    assert K.al("a")["yonler"] == {"duygular": {"isim": "n*1_", "etiketler": []}}  # zevk bölümü kapalı
    K.ac("a", "zevk"); assert K.al("a")["yonler"]["duygular"]["etiketler"] == ["caz"]
    K.ekle("a", "zevk", "caz"); assert K.yon_etiketleri(K.oku("a"), "duygular") == ["caz"]
    K.yon_ac_yeni("a", "müzik")
    def olmaz(*x):
        try: K.adlandir(*x)
        except ValueError: return True
    for i in range(K.BUYUK):
        assert olmaz("a", "müzik", "Ses")                             # küçükken isim yok
        K.ekle("a", "alan", f"e{i}"); K.yerlestir("a", "alan", f"e{i}", "müzik")
    assert olmaz("a", "müzik", "N*1_")                                # isim başka yönde
    K.adlandir("a", "müzik", "Ses"); assert K.oku("a")["yon"]["müzik"]["isim"] == "Ses"
    assert "hata" in K.al("../x")
    assert (Path(k) / "a.json").stat().st_mode & 0o77 == 0
print("Hepsi geçti.")
