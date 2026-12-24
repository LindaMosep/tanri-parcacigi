"""Tasarim beyni modulleri agda yalniz okunur: beyin-liste, beyin-al. Kaynak: ../tasarim-ekibi/beyin."""
import json, re
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent / "tasarim-ekibi/beyin"


def liste(_=None):
    return [{"ad": y.stem, "baslik": json.loads(y.read_text(encoding="utf-8"))["baslik"]} for y in sorted(KOK.glob("*.json"))]


def al(ad):
    if not re.fullmatch(r"[a-z0-9-]{1,30}", str(ad)) or not (KOK / f"{ad}.json").is_file():
        return {"hata": "böyle modül yok"}
    return json.loads((KOK / f"{ad}.json").read_text(encoding="utf-8"))
