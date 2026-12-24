#!/usr/bin/env python3
"""codec-hatti bağlantısı: parca.py <adım> <girdi> <çıktı klasörü>. "coz" imzalı sözlük ister."""
import json, sys
from pathlib import Path

adim, girdi, klasor = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])

if adim == "coz":
    import codec

    kayit = codec.coz("yazi", girdi.read_bytes())
    (klasor / "p.kayit").write_text(json.dumps(kayit, ensure_ascii=False), encoding="utf-8")
elif adim == "yazi":  # kayıt hatta geri döner
    (klasor / "p.txt").write_bytes(json.loads(girdi.read_bytes())["metin"].encode())
