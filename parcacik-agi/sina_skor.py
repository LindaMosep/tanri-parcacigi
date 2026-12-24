#!/usr/bin/env python3
"""python3 -I sina_skor.py : puan hesabini uydurma islerle sinar."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import skor

def is_(dosya, bedel, durum="bitti"): return {"dosya": set(dosya), "bedel": bedel, "durum": durum}

S, p = skor.puanla({1: is_(["a/x", "a/y"], 2000000), 2: is_(["a/x"], 20000000), 3: is_(["a/x", "b/z"], 2000000),
                    4: is_([], 2000000), 5: is_(["c/q"], 0), 6: is_(["c/r"], 2000000, "calisiyor")})
s = {x["no"]: x for x in S}
assert s[1]["bag"] == [2, 3] and s[2]["bag"] == [1, 3] and s[1]["yeni"] == 2 and s[2]["yeni"] == 0
assert s[1]["bulut"] > s[3]["bulut"] and s[3]["hub"]["b"] == {"dosya": 1, "yeni": 1} and s[3]["hub"]["a"]["yeni"] == 0
assert s[1]["skor"] == 100 and s[2]["skor"] == 0
assert [s[n]["neden"] for n in (4, 5, 6)] == ["dosya izi yok", "maliyet kaydı yok", "sürüyor"]
assert all(s[n]["skor"] is None for n in (4, 5, 6))
assert skor.puanla({}) == ([], 0.0)
assert skor.proje_yolu(str(skor.PROJELER / "a/b.py")) == "a/b.py" and skor.proje_yolu("/etc/passwd") is None
print("skor: geçti")
