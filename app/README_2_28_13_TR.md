# Virtual Khonshu 2.28.13 — Lunar Focus

Bu sürüm 2.28.12 kaynak paketinin üzerine uygulanmıştır. Eski görseller ve sesler yeniden üretilmemiştir.

## Kurulum
1. Eski uygulamayı kapatın ve kayıt dosyanızın yedeğini alın.
2. ZIP'i önceki Virtual_Khonshu klasörüyle aynı üst dizine, ayrı klasör olarak çıkarın. Eski klasörü silmeyin. Mevcut otomatik kayıt aktarım sistemi korunur.
3. Yeni klasörde `Virtual Khonshu.exe` veya `KHONSHU_2_BASLAT.bat` ile çalıştırın. Bu EXE önceki kaynak başlatıcısıdır; Python ve uygulamanın mevcut bağımlılıkları gerekir. Ollama ayarları da korunur. Bağımsız Windows paketi için `BUILD_STANDALONE.bat` kullanılabilir; burada derlenmemiştir.

## Yeni özellikler
- Focus: 25/5/15 dk, dört döngü varsayılan; özel süreler, döngüler, pause/resume, mola atlama, erken bitirme, isteğe bağlı Duties bağlantısı ve sessiz çalışma. Son döngü uzun molayla biter. Sayaç ana panel kapalıyken de ilerler; uygulamadan tamamen çıkınca oturum devam etmez.
- Divine Paperwork: 9 onaylı GIF ve hizalanmış kopyaları kilitli. Çalışma ağırlıkları 45/20/15/10/7/3; mola Resting/Lean Back; bitiş Finish. Moon Shade aynı oturumu paylaşır; eski pencere boyutu, konum, opaklık ve diğer ayarlar korunur. Ek sayaç widget'ı yoktur.
- Pray: enerji her ritüelde +10 (üst sınır 100); tepki RNG ve gizli Annoyance ile belirlenir. Mood mevcut WATCHING kutusunda gösterilir. Judge/Wrath için onaylı asa vurma GIF'i kullanılır. Kullanıcıya ceza veya shard kaybı yoktur.
- Pixel diyalog: ortak yazım motoru, noktalama beklemeleri, atlama, hız, ses ve instant text seçenekleri; günlük Oracle aynı sözü korur. Koyu Oracle paneli. Yedi onaylı ikon panodan kırpılmıştır. Blessing ve Focus ikonları değişmemiştir.

## Bilinen sınırlamalar
- Yeni dokuz kompozit Focus GIF'i varsayılan kostümü içerir. Mevcut satın alınan kozmetikler/kayıtları silinmez; normal görünüme dönünce geri kullanılır. GIF içine alternatif kostüm katmanları henüz uygulanmaz.
- Özel yeni idle hareketleri için ayrı çizilmiş tüm uzuv kareleri mevcut değildir. Basit dönüş, kaydırma ve aura kullanılır. Eski Moon Shade bildirim balonu statik kalır; ana diyalog/Oracle/Focus/tutorial için ortak typewriter kullanılır. Pixel yazı mevcut sistem fontunun bitmap ölçeklemesidir.
- Lean Back ve Finish'teki eski masa/art farkı onay gereği korunmuştur.
- 284 unittest başarılı; gerçek Tk Moon Shade yaşam döngüsü Xvfb altında smoke testinden geçti. Pygame burada kurulu olmadığından gerçek ana pencere çizimi ve Windows şeffaf pencere/EXE/ses davranışı doğrulanmadı. Bu nedenle sürüm Windows beta testine hazır kaynak paketidir, doğrulanmış standalone EXE değildir.

## İlk kontrol
Focus > Begin Focus > Pause > Resume; ana pencereyi gizle ve Moon Shade'e bak; geri aç; mola geçişlerini kontrol et. Oracle'ı tekrar aç ve Replay ritual dene; aynı günlük metin kalmalı. F3 ile yazı hızı, ses ve Moon Shade ayarlarını kontrol et. Hata olursa log dosyasını paylaş.
