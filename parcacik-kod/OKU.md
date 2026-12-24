# Parçacık kodu

"Kod yaz" motoru için: `oyun.parcacik.simule(adim, durum, n)` — bloğun n adım sonrasını verir.

- **Eşleşme:** parçacığın kimliği kod bloğunun metnidir. Aynı metin ikizini bulur.
- **Atlama:** hesaplanmış noktadan devam eder; durum kendini tekrarlıyorsa turları atlar.
- **Quarklar (bizim yorumumuz):** hesap, hafıza, denetim. Kayıttan gelen iz, ilk noktaları blokla tutmazsa kullanılmaz.
- **Koşul:** blok saf olmalı. Dış değişken, `Math.random` ve saat hata verir.
- Kendini tekrar etmeyen bir simülasyonun ilk hesabı hızlanmaz.
- Saklama yalnız bu tarayıcıda; başkasıyla paylaşılmaz.

Sınama: `node sina.mjs`

Bağlantı: `../oyun/kod/parca/` içindeki iki kısayol. Örnek: "Kod yaz" sayfasında "Atlama".
