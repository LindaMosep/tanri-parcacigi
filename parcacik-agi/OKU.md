# Parçacık ağı

Parçacıkların kendi şifreli ağı. **Coin, para, dış sunucu yok.**

## Durum
- Bu PC'de, deneme parçacıklarıyla sınandı.
- Telefona ya da başka cihaza **kurulmadı**.
- Kai'nin iş kuyruğu **henüz bağlı değil**.
- Ağda üç deneme işi var: `yanki`, `ozet`, `durum`.

## Ortak havuz
İndiren kişi bilgisayarını, telefonunu ve yerel yapay zekâsını katar. Tek dosya: `havuz.py`.

Havuzu tutan:

    python3 -I havuz.py ac <ag-adresi>:8945      # ev ağı adresi; yazılmazsa yalnız bu PC
    python3 -I havuz.py davet                    # tek kişilik kod, 24 saat

Katılan:

    python3 havuz.py katil KOD AD
    python3 havuz.py kat                         # Ctrl+C ile çeker
    python3 havuz.py sor "soru"

- Onaysız yapay zekâya soru gitmez. Onay: `python3 -I havuz.py onayla AD MODEL`, geri alma: `onay-kaldir AD`.
- Model adını üyenin cihazı bildirir; yalan söyleyebilir. Onay, o kişiye güvendiğin anlamına gelir.
- Katılana yalnız Python 3 gerekir. Havuzu tutana ayrıca `cryptography`.
- Katılan cihaz port açmaz; işi kendisi çeker.
- Yapay zekâ: cihazda çalışan Ollama ya da LM Studio. Bulut modeli ve abonelik girmez.
- Claude, ChatGPT, Gemini, Grok adlı modeller reddedilir. Herkes kendininkini `../kendi-yz` ile kullanır.
- Bilgisayar gücü şimdilik iki işe yarar: soru cevaplamak (model varsa) ve özet almak.
- İşi alan üye soruyu görür. Gizli şey sorma.
- Her işin kaydı: `veri/havuz/defter.jsonl` (kim, tür, saniye). Soru ve cevap yazılmaz.
- Telefonda (Termux), Windows'ta ve gerçek modelle **denenmedi**.
- İnternetten katılım için adres açmak gerekir; yapılmadı.
- Sınama: `python3 -I sina_havuz.py`

## İkiz moleküller
- Boştaki parçacık işe ya da ikizliğe gider: `../parcacik-ikiz/OKU.md`.

## Beyin ve maaş
- Her üye kendi beynini kurar: `havuz.py beyin kur "yönerge"`. Sorar: `havuz.py beyin sor "soru"`.
- Beynin yapay zekâsı havuzdan gelir; kişisel abonelik girmez.
- Her beyne günde 10.000 token maaş yatar. Değiştirmek: `havuz.py maas 20000` ya da `maas 20000 AD`.
- Üyenin her sorusu bakiyesinden düşer. Bakiye bitince ertesi güne kadar soru gitmez.
- Havuzu tutandan düşülmez, ona maaş da yatmaz. En çok 30 günlük maaş birikir.
- Token sayısını işi yapan cihaz bildirir; metnin boyunu aşamaz. Bildirmezse tahmin edilir, işaretlenir.
- Bütün hareketler tam sayı olarak `veri/havuz/token.jsonl` defterinde. Bakiye ve katkı yalnız oradan.
- **Geri dönüşüm:** harcanan token havuza döner, maaş önce oradan ödenir. Yetmeyen yeni basılır.
- Sağlama her an tutar: bakiyeler + geri dönüşüm havuzu = basılan.
- Bakiyeyi aşan harcama kaybolmaz; eksi bakiye olur, sonraki maaştan kapanır.
- Ayrılan üyenin bakiyesi havuza döner.
- Yönergeyi soruyu yanıtlayan üye görür. Gizli şey yazma.
- Havuz takip ekranı (`../havuz-takip`) bu defteri okur.
- Sınama `sina_havuz.py` içinde. Gerçek modelle denenmedi.

## Dış yapay zekâ seçimi
- Claude, ChatGPT ve Gemini ekli gelir.
- Üyeler ve havuzu tutan oylar; herkesin tek oyu var.
- Değişiklik için çoğunluk ve aynı yönde en az 2 oy gerekir.
- `havuz.py secim` gösterir, `havuz.py oy grok evet` oy verir.
- Liste yalnız onaydır: bağlantı ya da abonelik açmaz.
- Listeyi okuyan: `secim.onayli()`. Henüz hiçbir yer buna göre engellemiyor.

## Tasarım arşivi
- Projelerdeki bütün tasarımlar, eski sürümleriyle: `moduller/tasarim/`.
- Yalnız ekler, hiçbir şeyi silmez. Git'e girmez.
- Ağdan `tasarim-liste` ve `tasarim-al` ile okunur.
- Söz motoru her çalışınca yeniler. Elle: `python3 -I tasarim.py`.
- Üyelik dosyasında bu işler yazmayan eski parçacık veremez.

## İş geçmişi
- Projelerin git dalları ve eski halleri: `moduller/gecmis/liste.html`.
- Yalnız ekler. Silinen dal ve commit kayıtta kalır.
- Kayıtta dosya içeriği yok: başlık, tarih, dosya adı var.
- Ağdan `gecmis-liste` ve `gecmis-al` ile okunur.
- Söz motoru her çalışınca yeniler. Elle: `python3 -I gecmis.py`.
- Git'i olmayan projenin geçmişi tutulamaz.

## Kai Code modülleri
- Parçalar ve tasarım bağları ağdan `kod-liste` ve `kod-al` ile okunur.
- Yayındaki dosyalar `kod.py` içinde tek tek yazılıdır.
- Uzay görünümünde `Modüller` düğmesi bağları gösterir.

## Sohbet ve sorular
- Kai ile sohbet ve sorular tek derlemede: `python3 -I derle.py`.
- Dosyalar: `moduller/derleme/sohbet.md` ve `sorular.md`. Git'e girmez.
- Ağdan `sohbet-derle` ve `soru-derle` ile okunur.
- İstek: `{"ara": "...", "gun": "2026-12-23", "bas": 0}`; hepsi isteğe bağlı.
- Matristeki her üye bunları okuyabilir. Yeni eklenen üye bu işlerle gelir.
- Deneme sözleri ve başka kişilerin sözleri girmez.

## Canlı yayın
- Akşam yayını ağ üyelerine de gider. Yayın terminalinde `hedef ag ac`, sonra onay sözü.
- İzlemek: `python3 -I canli.py BEN YAYINCI | ffplay -`
- Kapalı başlar. Kapatınca parçalar silinir.
- Görünürlüğü yayıncı seçer: `hedef ag ac herkes`, `ozel` ya da `hub aile`.
- Üyeyi huba koymak: `python3 -I ag.py hub AD aile,is`. Ad yazılmazsa hubları silinir.
- İzni olmayan üye "yayın yok" görür.
- Üyelik dosyasının işlerinde `yayin-al` yazmayan eski parçacık veremez.
- Başka cihazda ve gerçek yayınla denenmedi.
- Sınama: `python3 -I sina_canli.py`

## Arama
- Tek komut: `python3 -I bul.py BEN [SÖZCÜK]`
- Açık yayınları, hubları ve toplulukları birlikte gösterir.
- Yayını görmene izin yoksa listede çıkmaz.
- Yayına başlık: `python3 -I canli.py baslik BEN "Akşam yayını" müzik,ses`
- Başlık yayınlar arasında kalır; yenisini yazınca değişir.
- Topluluklar yalnız benzer kişilerin kartlarından gelir.

## Yayılma
- İzleyen, aldığı yayını öteki üyelere aktarır. İzlemeyi bırakınca silinir.
- Kapatmak: `canli.py BEN YAYINCI --aktarma-yok`
- İzleyen önce yayıncıya gider; ulaşamazsa bir aktarandan alır.
- Parçaları yayıncı imzalar. Aktaran değiştiremez, izni olmayana veremez.
- Aktarmak için izleyenin parçacığı açık olmalı (`ag.py ac`).
- Açık parçacıklar yeni kodu yeniden açılınca alır.
- Yalnız bu PC'de sınandı.

## Benzer kişiler
- Beyni uyuşanlar birbirini yayın, hub ve topluluk aramasında bulur.
- Beyin kişilikten gelir; yayın, hub, topluluk elle yazılır.
- Kart kapalı başlar. Kart: `python3 -I benzer.py kart AD hub=ses`
- Arama: `python3 -I benzer.py ara AD hub`. Kapatma: `benzer.py kapat AD`.
- Uyuşma: en az 2 ortak etiket ve yüzde 20 örtüşme.
- Uyuşmayan kişi kartından hiçbir şey görmez.
- Sözler beyandır; doğruluğu denetlenmez.
- Eşanlamlılar eşleşmez. Kapalı cihazdaki kişi bulunmaz.
- Sınama: `python3 -I sina_benzer.py`

## Nasıl çalışır
- Her parçacığın kendi anahtarı var. Anahtar cihazda kalır.
- Matris, üyelerin listesidir: `veri/matris/`.
- Listede olmayan bağlanamaz. Bağlantı TLS 1.3 ile şifreli.
- İş, onu yapabilen en boştaki iki parçacığa gider; ilk cevap geçer.
- Ağdan gelen hiçbir şey komut olarak çalışmaz.

## Kullanım
    python3 -I ag.py kur pc 127.0.0.1:8940
    python3 -I ag.py kur goz 127.0.0.1:8941
    python3 -I ag.py ac goz
    python3 -I ag.py is pc ozet merhaba
    python3 -I ag.py matris pc
    python3 -I sina.py

## Günlükler
- Her kayıtlı kişinin günlüğü: `veri/matris/gunluk/<ad>/`.
- Ağdan okunmaz, git'e girmez.
- Açan ve yazan: `../kai-gunlugu/gunluk.py`.

## İmzalar
- Matriste her parçacığın **"buradaydı"** imzası durur.
- Yazan: kim, hangi iş, hangi sürüm, ne zaman, kaç kez.
- Katılınca bir imza; yaptığı her iş türü için bir satır.
- Parçacık başına en çok 20 satır. İşin içeriği tutulmaz.
- İmza parçacığın anahtarıyla atılır. Tutmayan satır görünmez.
- Kapalı parçacığın yalnız katılma imzası görünür.
- Görmek için: `ag.py matris pc` ya da uzay görünümü.

## Uzay görünümü
    python3 -I goruntu.py pc

- `veri/uzay.html` dosyasını tarayıcıda aç.
- Üyeler, üç boyutlu bir ızgaranın düğümlerinde durur; bakan merkezdedir.
- Çekildiği anı gösterir, canlı değildir. Yenilemek için komutu tekrar çalıştır.
- Deneme: `python3 -I goruntu.py --ornek`

## Başka cihaz eklemek
Henüz tek komutla olmuyor.
Cihazın anahtarı orada üretilmeli, yalnız üye dosyası taşınmalı.
Ev ağına açmak için adrese cihazın ev ağı adresi yazılır.

## CLI bölümü
- Komut satırı araçları, tasarım bağları ve imzalar: `veri/cli.html`.
- Yenilemek için: `python3 -I cli.py`. Ağdan `cli-liste` ile okunur.
- İmza, commit yazar satırıdır; kanıt değildir.
- Sınama: `python3 -I sina_cli.py`.

## Codec'ler
- Codec, gelen sinyali ortak kayda çevirir: tür ve metin.
- Şimdilik üç sinyal: yazı, iş olayı, kumanda. Ses ve ekran yok.
- Sözlükleri ağdan `codec-liste` ile okunur.
- "Çeviri motoru ekibi" imzalar. Bu ekip şimdilik tek bir anahtardır.
- İmzalamak: `python3 -I codec.py imzala`. Sınamak: `python3 -I sina_codec.py`.
- Henüz hiçbir modül codec'leri kullanmıyor.

## İş skorları
- Her iş için: bağlı işler, olasılık bulutu, genişlettiği hub, maliyet.
- Skor 0–100: harcadığına göre ne kadar iz bıraktı. Kaliteyi ölçmez.
- Bağ: aynı dosyaya dokunan öteki işler.
- Bulut: sonraki bağlı işler, onların yarısı kadar ikinci halka, boş dosyaların olasılığı.
- Hub: `~/Projects` altındaki proje.
- Maliyet: oturum kaydındaki ağırlıklı token. Para değil, model farkı yok.
- Dosya izi: düzenlemeler, `cat >` ile yazılanlar ve işin attığı commit'ler.
- Bak: `python3 -I skor.py`, sonra `veri/skor.html`. Ağdan `skor-liste`.
- Ağa yalnız sayılar ve proje adları gider, işin metni gitmez.
- Sınama: `python3 -I sina_skor.py`.

## Profil
- GitHub profili, geçmiş ve işler: `moduller/profil/profil.html`. Git'e girmez.
- Yenilemek için: `python3 -I profil.py`. Ağdan `profil-al` ile okunur.
- GitHub'dan yalnız herkese açık bilgi okunur. GitHub'a bir şey yazılmaz.
- Üyelik dosyasında `profil-al` yazmayan eski parçacık veremez.

## Kişilik
- Her kişinin beyni dört bölüm: zevk, tercih, yaşantı, alan.
- Dosyalar: `veri/matris/kisilik/<ad>.json`. Git'e girmez.
- Her bölüm kapalı başlar. Kapalı bölüm ağa çıkmaz, eşleşmede kullanılmaz.
- Açmak: `python3 -I kisilik.py ac sahip alan`
- Sahibinkini doldurmak: `python3 -I kisilik.py topla`
- Benzer kişi araması (`benzer.py`) beyni yalnız buradan alır.
- Uyum, aynı yazılan etiketlerdir; anlam benzerliğine bakmaz.
- Ağdan `kisilik-al` ile okunur.
- Üyelik dosyasında bu işler yazmayan eski parçacık veremez.
- Sınama: `python3 -I sina_kisilik.py`

## Yönler
- Tek beyinde ayrı alanlar; her birinin kendi ismi olabilir.
- Açmak: `python3 -I kisilik.py yon AD duygular İSİM`
- Etiket koymak: `kisilik.py yerlestir AD BÖLÜM ETİKET YÖN`
- Adsız yön 8 etikete ulaşınca isim alır: `kisilik.py adlandir AD YÖN İSİM`
- Yön kapalı başlar. Açmadan ismi ağa çıkmaz: `kisilik.py yon-ac AD YÖN`
- Benzer kişi araması yönlere bakmaz.

## Kaynak havuzu
- Ekran kartı belleği, RAM ve disk paylaşılır: `kaynak.py`.
- Pay kapalı başlar: `python3 -I kaynak.py ver AD vram=256 ram=512 disk=1024` (MB).
- Payı görmek için: `python3 -I kaynak.py durum AD`.
- Çizilen nesne (`Kaynak.ciz`) bu cihazın ekran kartına taşınır.
- Yer kalmazsa en eski çizilen RAM'e, diske ya da komşuya iner.
- Komşunun ekran kartı yalnız depodur; oradaki veriyle doğrudan çizim yapılmaz.
- Veriyi yalnız sahibi okur. Payı veren cihaz sahibi ise verinin içini görebilir.
- Havuz önbellektir: kapanan cihazdaki veri gider, asıl kopya sizde kalmalı.
- Bir üye, açılan payın tamamını doldurabilir.
- Henüz hiçbir uygulama havuzu kullanmıyor. İkinci cihazda denenmedi.
- Ekran kartı yalnız NVIDIA ile çalışır.
- Sınama: `python3 -I sina_kaynak.py`
