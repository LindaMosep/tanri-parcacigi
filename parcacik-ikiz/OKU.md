# İkiz moleküller

Parçacık ağı (`../parcacik-agi`) için: boşta duran parçacık kalmasın.

- **Boşta durmaz:** bekleyen iş yoksa, tek başına çalışılan bir işin ikizi olur.
- **İhtiyaca gider:** önce sahipsiz iş, onların içinde önce soru.
- **Işınlanır:** iş yapılamazsa ya da üye Ctrl+C ile çekilirse iş hemen başkasına geçer.
- **İkiz çalışır:** bir iş en çok iki parçacıkta; ilk cevap geçer.
- Ağda (`ag.py`) iş, en boştaki iki parçacığa birlikte gider.

## Bedeli
- Soruyu iki üye görür.
- Cihazlar boşta çalışır: elektrik ve pil harcar.
- Geç kalan ikize token yazılmaz.
- İkiz, başladığı işi yarıda kesmez; yeni soru o bitene kadar bekleyebilir.

## Sınırlar
- Haber vermeden kopan ve ikizi olmayan üyenin işi 5 dakika sonra devredilir.
- Katılanlar yeni `havuz.py` almalı; eskisi çekilirken işi bırakmaz.
- Açık parçacıklar yeni kodu yeniden açılınca alır.
- Yalnız bu PC'de, deneme parçacıklarıyla sınandı.

Sınama: `python3 -I sina.py`. Bu klasör silinirse havuz ve ağ eski usul çalışır.
