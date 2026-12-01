# 2.28.21 — Restless Moon (AFK test)

- Moon Shade masaüstünde görünürken Windows klavye/fare boşta kalma süresini yerel GetLastInputInfo ile okur; tuşları, fare koordinatlarını veya ekran içeriğini kaydetmez. Varsayılan 2 dakika. Windows dışında otomatik AFK devriyesi etkinleşmez.
- Mevcut kilitli ayakta duran sprite kısa yatay rotalarda yaklaşık 52 px/s süzülür; 100–300 px hedef mesafesi, 5–12 s bekleme. Otomatik yön seçiliyse hareket yönüne döner. Ana ekranın çalışma alanında kalır; çoklu monitör gezintisi yok. Yeni yürüyüş çizimi yok.
- İlk yorum 20–40 s sonra, sonraki yorumlar 75–150 s arayla. Sabit İngilizce yerel cümleler; Ollama gerekmez. AFK konuşmaları sessiz ve gerçek görev bildirimlerine öncelik verir. Kullanıcı tekrar giriş yaptığında yaklaşık 250 ms içinde durur. Focus, Still, gizli pet veya sürükleme sırasında devriye yok.
- Settings > Moon Shade veya sağ tık menüsünde AFK patrol, AFK after (1/2/5/10 min), AFK comments ayrı ayrı ayarlanabilir. Kayıt taşıma sistemi korunur. Tüm önceki görsel dosyaları birebir korunur.
- Kaynak test paketi; yeni standalone EXE derlenmedi. Önceki launcher EXE kaynak paketinde tutulmuştur; doğrudan `KHONSHU_2_BASLAT.bat` ile kaynak sürümünü aç. Windows bağımsız EXE için BUILD_STANDALONE.bat.
- Windows canlı test: AFK after = 1 min seç, Moon Shade'e geç, klavye/fareyi 1 dk kullanma. Süzülme, sınırlar, yorum ve fare hareketiyle durmayı doğrula. Focus ve Still davranışını kontrol et. Bu ortamda gerçek Windows/Tk davranışı denenmedi.
- 343 test: 332 başarılı, 1 atlanan, 7 başarısız, 3 hata (önceki 2.28.20 ile aynı test isimleri). Hedefli 52 test, 10 yeni AFK testi dahil, başarılı. Görsel bütünlüğü önceki ZIP ve kilit manifesti üzerinden doğrulandı.
