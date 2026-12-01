# Virtual Khonshu 2.28.14 — Startup Recovery

2.28.13 Lunar Focus paketinin tam, temiz kurulum arşivi. 2.28.12 ve 2.28.13 kaynakları karşılaştırıldı. Onaylı animasyonlar ve tüm görsel/ses dosyaları değiştirilmedi.

## Başlatma
1. Önceki Khonshu'yu normal şekilde kapatın.
2. ZIP'in tamamını eski sürümün yanındaki yeni klasöre çıkarın. Eski klasörü ve state JSON'u silmeyin.
3. `Virtual Khonshu.exe` çalıştırın. Kaynak pakette EXE bir Windows başlatıcısıdır; önceki sürüm gibi mevcut Python, Pygame, Pillow ve Tk kurulumunu kullanır.
4. Açılmazsa `KHONSHU_GUVENLI_BASLAT.bat` kullanın. Bu mod ses, özel piksel font ve Moon Shade'i devre dışı bırakır; Focus ve kayıtlar korunur. Normal EXE ile eski görünüm/özellikler geri gelir.
5. `KHONSHU_ACILIS_TESTI.bat` normal pencere ve Focus ekranının ilk karelerini gerçek kurulu Pygame ile dener; kayıtlı ilerlemeyi değiştirmez. Diğer Khonshu sürümlerinin kapalı olması gerekir.

## Hata kaydı
Hata mesajında traceback ve gerçek log yolu gösterilir. `SHOW_ERROR_LOG.bat` paket klasörü, `%LOCALAPPDATA%\VirtualKhonshu` ve `%TEMP%\VirtualKhonshu` konumlarını kontrol eder. `khonshu_launcher.log` erken import ve başlatıcı hatalarını da içerir.

## Doğrulama
- 288 otomatik test başarılı (Xvfb altında Tk entegrasyonu dahil).
- Ana ekran ve Focus ilk karelerinin Python kontrol akışı simüle edilmiş Pygame ile başarılı; gerçek SDL görüntüsü test edilmedi.
- Windows x64 GUI başlatıcısı yeniden derlendi. Bu Linux ortamında Windows EXE çalıştırılamadı; Pygame kurulu değil. Asıl Windows çökmesinin nedeni log olmadan kesinleştirilmedi.
- Standalone Windows derleme betiği gerçek ana pencere/Focus açılış kontrolünü de zorunlu kılıyor. Bu paket bağımsız Python runtime içermez.
