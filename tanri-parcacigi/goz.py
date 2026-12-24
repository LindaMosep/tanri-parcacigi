#!/usr/bin/env -S python3 -I
"""Göz: USB kamera Tanrı Parçacığı'na görüntü kaynağı olur.

Kendiliğinden açmaz, sürekli kaydetmez, kameraya bir şey yazmaz.
  goz.py       kameraları listeler (görüntü almaz)
  goz.py kare  tek kare alır (/dev/videoN ile seçilebilir)
"""
import os
import subprocess
import sys
from pathlib import Path


def kameralar():
    """Görüntü veren aygıtlar: [(yol, ad)]. Aygıtı açmaz."""
    bulunan = []
    for d in sorted(Path("/sys/class/video4linux").glob("video*"),
                    key=lambda p: int(p.name[5:])):
        # index 0 görüntü düğümü; öbürleri yardımcı veri düğümü
        if (d / "index").read_text().strip() == "0":
            bulunan.append((f"/dev/{d.name}", (d / "name").read_text().strip()))
    return bulunan


def kare(aygit):
    """Tek kare alır; diske değil, bellekteki oturum klasörüne yazar."""
    klasor = os.environ.get("XDG_RUNTIME_DIR")
    if not klasor:
        sys.exit("Oturum klasörü yok; kare alınmadı.")
    hedef = Path(klasor) / "tp-goz.jpg"
    hedef.unlink(missing_ok=True)  # eski kare yeni sanılmasın
    os.umask(0o077)
    try:
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error",
                        "-f", "v4l2", "-i", aygit,
                        "-frames:v", "1", str(hedef)], check=True, timeout=15)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        sys.exit("Kare alınamadı.")
    return hedef


def main(a):
    liste = kameralar()
    if not liste:
        sys.exit("Kamera yok. Cihazı takıp 'PC camera' kipini seç.")
    if not a:
        for yol, ad in liste:
            print(f"{yol}  {ad}")
    elif a[0] == "kare":
        yollar = [y for y, _ in liste]
        if len(a) == 1 and len(yollar) > 1:
            sys.exit("Birden çok kamera var: " + " ".join(yollar))
        aygit = a[1] if len(a) > 1 else yollar[0]
        if aygit not in yollar:
            sys.exit(f"Böyle bir kamera yok: {aygit}")
        print(kare(aygit))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
