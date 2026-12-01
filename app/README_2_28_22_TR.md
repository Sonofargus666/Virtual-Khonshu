# Virtual Khonshu 2.28.22 — Steady Moon

Onaylanan AFK Stable Follow & Turn davranışının kaynak kod entegrasyonu.
- AFK devriyesinde dikey bob ve bağımsız yatay salınım yok. Normal Float/Dynamic ayarları AFK dışında aynen korunur.
- Automatic yön ayarında sadece sprite hareket yönüne döner; duraklamalarda son yön korunur. Kullanıcının seçtiği Left/Right ayarı korunur.
- AFK konuşma balonu, pet ile aynı ekran koordinatlarından sabit (4,4) yerel başlangıç konumunu alır. Kenarda taraf değiştirme veya yazı aynalama yok. Mevcut çalışma alanı sınırları geçerlidir.
- Balon bağımsız pencere opaklığıyla 300 ms giriş ve çıkış fade yapar; karakterin opaklığını değiştirmez. Erken kapatma fade ile yapılır; ana pencereye dönüşte veya gerçek görev bildirimi geldiğinde AFK balonu bekletilmeden gizlenir. Windows için pasif, odağı çalmayan pencere stili kullanılır.
- Sekiz AFK repliği, devriye hızı ve zamanlaması, bütün Focus görselleri ve kayıt taşıma sistemi korunur.
- Kaynak test paketi: `KHONSHU_2_BASLAT.bat` ile aç. Windows standalone EXE bu sürümde henüz derlenmedi; pakette önceki launcher EXE bulunur. Windows gerçek masaüstü/çoklu pencere kompozitörü testi henüz yapılmadı.
- Hedefli 58 test geçti. Xvfb/Tk altında tam regresyon: 348 test, 347 başarılı, 1 atlandı; eski sürüm aynı ortamda 343 test, 342 başarılı, 1 atlandı. Windows canlı testinde AFK after = 1 min yap, hareket ve fade'i kontrol et, kenarlarda yön dönüşlerini gözle, girişle devriyenin durduğunu doğrula.
