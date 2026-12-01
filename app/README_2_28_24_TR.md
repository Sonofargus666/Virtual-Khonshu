# Virtual Khonshu 2.28.24 — Impatient Moon

- AFK sırasında 5–12 saniyelik duraklamalarda eski float/dynamic osilatörü çalışmaz. Gerçek giriş algılandığında son konum ve yön korunur; eski bobbing yeniden başlamaz. Kullanıcı hareket modunu değiştirirse veya pet yeniden açılırsa normal idle hareketi geri dönebilir. Focus animasyonları ayrı tutuldu.
- Aktif devriye esnasında her 25 ms animasyon adımında Windows giriş durumu okunur; ekran alanı 250 ms aralıkla kontrol edilir. Gerçek Windows gecikmesi bu ortamda ölçülmedi.
- 21 AFK repliği, 13 yeni absürt mitolojik yorum. Varsayılan AFK eşiği 2 dk, ilk yorum 20–40 sn, devamı 75–150 sn. Dönüşte tek seferlik "At last, mortal. You finally made it back." balonu; yorumlar kapalıysa veya gerçek hatırlatıcı varsa gösterilmez. Focus ya da ana pencere devriyeyi durdurduğunda dönüş repliği çıkmaz. Doğrudan pet menüsüne tıklama/sürükleme devriyeyi keser; bu etkileşimde ayrı dönüş repliği yoktur.
- Sabit balon, 300 ms fade, yazı yönü ve Break render düzeltmesi korunur.
- 361 test: 360 başarılı, 1 atlandı. Önceki sürümdeki sürüm numarası ve hareket fonksiyonu bağlantısını kontrol eden testler güncellendi. Gerçek Windows ve canlı Pygame arayüzü test edilmedi. Standalone EXE yeniden derlenmedi; mevcut launcher korunur. Kaynak test paketi.
