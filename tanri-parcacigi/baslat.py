#!/usr/bin/env -S python3 -I
"""Kapali sayfa sunucularini gecici birim olarak baslatir. Pencere acmaz, hicbir seyi durdurmaz, kalici ayar yazmaz.

Yalniz moduller.json'da "servis" yazili moduller baslar: yayin, kayit, mesaj ve ses isleri yazili degildir.
`--dene` yalniz ne baslayacagini yazar.
"""
import json, shutil, socket, subprocess, sys
from pathlib import Path


def acik(kapi):
    with socket.socket() as s:
        s.settimeout(.3)
        return s.connect_ex(("127.0.0.1", kapi)) == 0


def eksikler(moduller, acik_mi=acik):
    """Baslatilacaklar: (ad, birim, klasor, komut)."""
    for m in moduller:
        s, yer = m.get("servis"), Path(m["yer"]).expanduser()
        if s and m.get("kapi") and yer.is_dir() and not acik_mi(m["kapi"]):
            yield m["ad"], s["birim"], yer, s["komut"]


def main():
    liste = json.loads((Path(__file__).resolve().parent / "moduller.json").read_text(encoding="utf-8"))["moduller"]
    for ad, birim, yer, komut in eksikler(liste):
        program = shutil.which(komut[0])
        if "--dene" in sys.argv:
            print(f"başlar: {ad}")
        elif not program:
            print(f"{ad}: {komut[0]} yok", file=sys.stderr)
        else:
            r = subprocess.run(["systemd-run", "--user", "-q", "--collect", f"--unit={birim}",
                                f"--working-directory={yer}", program, *komut[1:]], capture_output=True, text=True)
            print(f"{ad}: başladı" if not r.returncode else f"{ad}: başlamadı ({r.stderr.strip()})")


if __name__ == "__main__":
    main()
