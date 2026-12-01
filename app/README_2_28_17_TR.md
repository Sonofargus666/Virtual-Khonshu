# Virtual Khonshu 2.28.17 — Moonlit Header

- Onaylı üst barın görseli doğrudan son konseptten kırpıldı; piramit yok. Ay, bulutlar, ağaç ve altın çerçeve korunuyor. Mevcut Moon Shards ikonu ve canlı bakiye ayrıca çiziliyor.
- Sağdaki dört simge: Notifications, Timed reminders, Settings (F3), Fullscreen (F11). Üzerine gelince açıklama görünür.
- Pencere yeniden boyutlandırılabilir; F11 veya üst bardaki tam ekran simgesiyle geçiş, Esc ile tam ekrandan çıkış. 1024 × 760 mantıksal tasarım alanı orantılı ölçeklenir. Geniş ekranlarda yanlarda koyu boşluklar kalabilir; tasarımlar kırpılmaz veya esnetilmez. Tam ekran kapatılınca önceki pencere boyutu geri yüklenir.
- Moon Shade davranışı, 17% Frustration ve mevcut dokuz animasyon değişmedi. Eski görsel/ses dosyaları korunur.
- ZIP'i eski sürümün yanına yeni klasöre çıkarıp eski uygulamayı tamamen kapatın. Virtual Khonshu.exe'yi çalıştırın; önceki kayıtların otomatik aktarımı korunuyor.
- Bu paket Python tabanlı mevcut Windows başlatıcısını içerir; ayrı bir PyInstaller standalone derlemesi değildir. Kurulu Python/Pygame/Pillow ile çalışır.
- 301 test: 300 başarılı, 1 atlandı (gerçek Pygame kurulu değil). Tk testleri Xvfb ile çalıştı; Pygame açılış ve tam ekran geçişi simülasyonla test edildi. Windows tam ekranı gerçek sistemde doğrulanmadı.
