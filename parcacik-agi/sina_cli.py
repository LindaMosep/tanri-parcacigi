#!/usr/bin/env python3
"""CLI bolumunun sinamasi: python3 -I sina_cli.py"""
import subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ag, cli, tasarim

with tempfile.TemporaryDirectory() as k:
    p = Path(k); d = p / "kai-code"; d.mkdir()
    def g(*a): subprocess.run(["git", "-C", str(d), "-c", "user.name=s", "-c", "user.email=s@s", *a], check=True, capture_output=True)
    g("init"); (d / "web.html").write_text("<b>"); g("add", ".")
    g("commit", "-m", "<i>ilk</i>\n\nCo-Authored-By: Deneme <gizli@ornek.com>")
    tasarim.DEPO = p / "depo"; tasarim.topla(p)
    B = cli.bolum(projeler=p)
    kai = next(s for s in B if s["komut"] == "kai-code")
    assert kai["tasarim"] == ["web.html"], kai
    assert kai["imza"][0]["kim"] == "Deneme" and kai["surum"] == kai["imza"][0]["commit"], kai
    S = cli.sayfa(B)
    assert "gizli@" not in S and "<i>ilk" not in S and "&lt;i&gt;ilk" in S
    assert ag.ISLER["cli-liste"] is cli.bolum
print("Hepsi geçti.")
