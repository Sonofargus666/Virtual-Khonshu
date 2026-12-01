# Virtual Khonshu 2.28.16 — Readable Dialogue

2.28.15 sürümünde küçük çözünürlükte çizilip büyütülen piksel font okunamıyordu. Ana diyalogda gerçek boyutunda anti-aliasing uygulanmış Consolas 18, başlıkta Consolas 27, arayüzde Segoe UI 15 ve küçük durum yazılarında Segoe UI 13, Focus sayacında Consolas 40 kullanılır. Moon Shards değeri 18 boyutundadır. Font dosyaları pakete eklenmedi; Windows sistem fontları ve Pygame varsayılan yedek fontu kullanılır. Harf harf yazım, ses, hız, Oracle replay ve önceki yüzey hotfix'i değişmedi. Hiçbir görsel veya animasyon yeniden üretilmedi.

Kurulum: eski uygulamayı kapatın, ZIP'i önceki klasörün yanına tamamen çıkarın, Virtual Khonshu.exe çalıştırın. Eski klasörü ve kayıtları koruyun. Otomatik kayıt taşıma değişmedi. Başlatıcı Windows x64 için yeniden derlendi; kurulu Python/Pygame/Pillow/Tk kullanır. Gerçek Windows/Pygame görüntüsü bu ortamda doğrulanmadı.

Test: Xvfb altında 295 test, 294 başarılı, 1 atlandı (gerçek Pygame mevcut değil). Başlangıç simülasyonu native 15 boyutlu anti-alias Settings metnini ve native 40 boyutlu Focus sayacını doğruladı. Önceki 8-bit yüzey testleri korunmuştur.
