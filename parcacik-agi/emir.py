"""Imza istenmeyen yerel emirler. Yalniz okuma."""
import json
from pathlib import Path

DOSYA = Path(__file__).resolve().parent.parent / "imza-zinciri" / "veri" / "yayin.jsonl"


def liste(v):
    try:
        satirlar = DOSYA.read_text(encoding="utf-8").splitlines()[-50:]
    except FileNotFoundError:
        return []
    return [json.loads(s) for s in satirlar]
