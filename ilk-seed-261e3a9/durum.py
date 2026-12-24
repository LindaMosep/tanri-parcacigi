#!/usr/bin/env -S python3 -I
"""Tanri Parcacigi modullerinin durumunu gosterir; hicbir seyi baslatmaz ya da degistirmez."""
import json, socket
from pathlib import Path
K = Path(__file__).resolve().parent
for m in json.loads((K / "moduller.json").read_text(encoding="utf-8"))["moduller"]:
    var, k = Path(m["yer"]).expanduser().is_dir(), m["kapi"]
    with socket.socket() as s:
        s.settimeout(.3); acik = k and s.connect_ex(("<ag-adresi>" if k == 8170 else "127.0.0.1", k)) == 0
    print(f"{m['ad']:<28}{'KLASÖR YOK' if not var else 'açık' if acik else 'KAPALI' if k else m['durum']}")
