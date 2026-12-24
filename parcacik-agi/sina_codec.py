import json, os, sys, tempfile
from pathlib import Path
t = tempfile.TemporaryDirectory(); os.environ["AG_VERI"] = t.name
sys.path.insert(0, str(Path(__file__).resolve().parent))
import codec
assert codec.liste() == {}
codec.imzala()
assert set(codec.liste()) == {"yazi", "olay", "kumanda"}
assert codec.coz("kumanda", b'{"ne":"ses","deger":5}') == {"tur": "kumanda", "metin": "ses"}
assert codec.coz("yazi", "s\u0327ey".encode())["metin"] == "şey"
y = codec.VERI / "sozlukler.json"; L = json.loads(y.read_text()); L["olay"]["sozluk"]["alan"] = "komut"; y.write_text(json.dumps(L))
assert "olay" not in codec.liste()
try: codec.coz("olay", b"{}"); raise SystemExit("imzasız sözlük çözdü")
except ValueError: pass
print("codec sınaması geçti")
