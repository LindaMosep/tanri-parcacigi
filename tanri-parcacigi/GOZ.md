# Göz: USB kamera

**Kameranın içine Tanrı Parçacığı kurulmaz.**
Kamera bilgisayara görüntü veren göz olabilir.
PC kamera kipi bu cihazda henüz görülmedi.

**Cihaza hiçbir şey yazma.** Yazılımının yedeği yok.
Yanlış yazılım onu kalıcı bozabilir.

## Kimlik (2026-12-23, çekirdek kaydı)

- USB `0219:3280`, "Generic GENERAL - AUDIO"
- Disk yüzü: "Buildwin Media-Player 1.00", boyut 0
- Görülen tek arayüz: 4 numara, depolama
- Model ve yonga bilinmiyor.
  Büyük olasılıkla Buildwin AX32xx ailesinden.

## Neden içine kurulmaz

- Benzer cihazlarda küçük bir OpenRISC işlemci var.
- Yazılım 1-8 MB'lık bellek yongasında duruyor.
- Linux, Python ya da tarayıcı çalışmıyor.
- Yalnız ona özel yazılmış küçük program çalışır.

## Bulunan araçlar (denenmedi, başka kartlar için)

- github.com/harukaappscreate/toycam-pyxel-mml
- github.com/harukaappscreate/actioncam-pyxel-mml
- github.com/tbelbek/luxorparts-kdc030d-re
- linux-hardware.org/?id=usb:0219-3280

## Kullanım

1. Kamerayı tak, menüden **PC camera** seç.
2. `./goz.py` kamerayı listeler.
3. `./goz.py kare` tek kare alır.
