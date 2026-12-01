# Virtual Khonshu 2.28.23 — Wandering Moon

- Coffee Spawn ve Scarab Companion kaynak GIF'leri değiştirilmedi. İki animasyonun ters kaynak yönü yalnızca render sırasında normalize edilir: Lunar Focus ana panelinde Writing ile aynı yön, Moon Shade'de ise seçili Left/Right/Automatic yönüne uygun görüntü. Diğer animasyonların yönü değişmedi.
- AFK devriyesi artık bir eksene sabit değil: kullanılabilir ana ekranın dört bölgesi ve merkezini karıştırılmış sırayla ziyaret eder. 52 piksel/s vektör hızı; 5–12 saniye duraklama; ekran çalışma alanı dışına çıkmaz. Dikey ve çapraz hareket rota hareketidir, bobbing değildir. Çoklu monitör dolaşımı eklenmedi.
- 2 dakika varsayılan; Settings > Moon Shade > AFK after (min): 1, 2, 5, 10 dakika. İlk yorum 20–40 s sonra, devamı 75–150 s. Mouse/klavye girişi devriyeyi keser; Focus, Still, ana pencere görünürken devriye yapılmaz.
- Sabit balon konumu, 300 ms fade, sekiz replik ve yalnızca karakterin yatay hareket yönüne dönmesi korunur.
- Hedefli 26/26 test başarılı. Xvfb/Tk tam regresyon: 353 test, 352 başarılı, 1 atlandı. 112 görsel/ses dosyası önceki ZIP ile birebir eşleşti. Gerçek Windows masaüstü ve Pygame canlı UI testi yapılmadı; standalone EXE yeniden derlenmedi. Paket kaynak test paketidir; KHONSHU_2_BASLAT.bat ile başlatılabilir. Önceki launcher EXE korunur.
