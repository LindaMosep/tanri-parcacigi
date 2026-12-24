"""Ikiz molekuller: bostaki parcacik ihtiyac olan ise gider, is yoksa calisanin ikizi olur.
Ag ve dosya bilmez; yalniz secim yapar. Bu klasor silinirse havuz ve ag eski halinde calisir."""
import queue, random, threading

IKIZ = 2   # bir iste ayni anda en cok bu kadar parcacik


def sec(isler, ad, turler, an):
    """Bos kalan 'ad' icin (no, is) ya da None. 'isler' havuzun is sozlugudur; degistirilmez.

    Once sahipsiz is, sonra tek basina calisilan is. Ikisinde de once soru (onu az cihaz yapabilir),
    sonra en eski."""
    uygun = [(no, s) for no, s in isler.items()
             if s["durum"] != "bitti" and s["tur"] in turler and s["veren"] != ad
             and ad not in s.get("dusen", ()) and ad not in s.get("yapanlar", ())]
    sahipsiz = [(no, s) for no, s in uygun if s["durum"] == "bekliyor" or s["son"] < an]
    tek = [(no, s) for no, s in uygun if s["durum"] == "verildi" and len(s.get("yapanlar", ())) < IKIZ]
    for L in (sahipsiz, tek):
        if L: return min(L, key=lambda x: (x[1]["tur"] != "soru", x[1]["eklendi"]))
    return None


def yaris(adaylar, yuk, gonder):
    """Isi en az yuklu iki parcaciga birden yollar; ilk basarili cevap (ad, sonuc) doner.

    Ikisi de olurse is siradaki ciftte isinlanir. yuk(ad) sayi doner, gonder(ad) sonuc doner;
    ikisi de OSError/ValueError atabilir. Yalniz tekrarlanmasi zararsiz isler icindir."""
    def olc(ad, kutu):
        try: kutu.put((ad, yuk(ad)))
        except (OSError, ValueError, KeyError, TypeError): kutu.put((ad, float("inf")))

    def yap(ad, kutu):
        try: kutu.put((ad, True, gonder(ad)))
        except Exception as e: kutu.put((ad, False, e))

    def baslat(f, *a):
        threading.Thread(target=f, args=a, daemon=True).start()   # yavas ikiz cikisi bekletmez

    kutu = queue.Queue()
    for ad in adaylar: baslat(olc, ad, kutu)
    yukler = dict(kutu.get() for _ in adaylar)
    sira = random.sample(list(adaylar), len(adaylar))   # esit yukte hep ayni ikili secilmesin
    sira.sort(key=yukler.get)
    hata = "bu işi yapabilen parçacık yok"
    for i in range(0, len(sira), IKIZ):
        kutu, cift = queue.Queue(), sira[i:i + IKIZ]
        for ad in cift: baslat(yap, ad, kutu)
        for _ in cift:
            ad, oldu, c = kutu.get()
            if oldu: return ad, c
            hata = f"{ad}: {c}"
    raise OSError(hata)
