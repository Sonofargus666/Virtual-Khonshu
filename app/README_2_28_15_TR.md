# Virtual Khonshu 2.28.15 — Pixel Surface Hotfix

Windows ekran görüntüsündeki kesin hata: `draw_button` içinde Settings (F3) metni `pygame.transform.smoothscale` ile ölçeklenirken 8 bitlik paletli font yüzeyi reddediliyordu. Aynı risk Moon Shards sayacında da vardı. İki üretim çağrısı ortak `fit_pixel_width` fonksiyonuna taşındı. Fonksiyon en-boy oranını koruyan nearest-neighbor `pygame.transform.scale` kullanır; font ve pixel art görünümü korunur.

Kurulum: Eski uygulamayı kapatın; arşivin tamamını eski sürümün yanındaki ayrı bir klasöre çıkarıp `Virtual Khonshu.exe` dosyasını çalıştırın. Eski klasörü ve kayıt dosyasını silmeyin. Önceki otomatik kayıt aktarımı değişmedi. EXE bir Windows başlatıcısıdır ve daha önceki gibi kurulu Python/Pygame/Pillow/Tk kullanır.

İsteğe bağlı `KHONSHU_ACILIS_TESTI.bat` gerçek kurulu Pygame ile ana ekran ve Focus ilk 8 karesini kontrol eder; `KHONSHU_GUVENLI_BASLAT.bat` güvenli açılış için korunmuştur. Sorun çıkarsa ekran görüntüsündeki traceback yeterlidir.

Test: 293 test, 292 başarılı, 1 atlandı (gerçek Pygame bu ortamda kurulu değil). Eski kaynak, yeni 8-bit duyarlı simülasyonla aynı Settings (F3) hatasını yeniden üretti; yeni kaynak ana ekran/Focus 8 kare ve 242 adet 8-bit ölçeklendirme işlemiyle geçti. Windows EXE x64 olarak yeniden derlendi; Windows üzerinde gerçek GUI açılışı doğrulanmadı. Görsel/ses dosyaları önceki ZIP ile byte düzeyinde karşılaştırıldı. Yeni özellik veya art değişikliği yok.
