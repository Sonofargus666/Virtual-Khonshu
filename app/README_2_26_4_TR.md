# Virtual Khonshu 2.26.4 — Visible Window Hotfix

## Normal kullanım
1. Eski sürümü Quit / Q ile tamamen kapatın (Moon Shade dahil).
2. ZIP'in tamamını eski sürüm klasörünün yanına ayıklayın. Eski klasörü veya kayıt dosyalarını silmeyin.
3. Yeni klasördeki **Virtual Khonshu.exe** dosyasını açın. CMD görünmeden ana pencerenin açılması amaçlanmaktadır. Python/Pygame ve Ollama gereksinimleri değişmedi.

## Başlatıcı düzeltmeleri
- Çalışan BAT gibi `py -3` ile seçilen gerçek Python ortamına öncelik verilir. Pygame'in yüklenebildiği kontrol edilir.
- Ana uygulama `python.exe` ve CREATE_NO_WINDOW ile başlatılır. Windows'a ilk grafik pencereyi gizleme talimatı gönderilmez (STARTF_USESHOWWINDOW / SW_HIDE kaldırıldı).
- Açılış günlüğüne Python seçimi, hatalar ve çıkış durumu kaydedilir. Başarısız süreç başlangıcında görünür hata mesajı gösterilir.
- Moon Shade çocuk süreci sessiz modda varsa aynı ortamın `pythonw.exe` yorumlayıcısıyla açılır.
- EXE ikonu ve Windows uygulama kimliği korunur. Tüm mevcut sohbet, hatırlatıcı, görev, Oracle, ses ve kayıt özellikleri korunur. Onaylı görsel/ses dosyaları değişmedi.

## Pencere yine açılmazsa
`khonshu_launcher.log` dosyasının son başlangıç bölümünü inceleyin. EXE hiç log oluşturmuyorsa, Windows dosyayı başlatmamış olabilir. Windows güvenlik ayarlarını devre dışı bırakmayın. Gerekirse `KHONSHU_TANI.bat` ile görünür tanı başlatıcısını çalıştırın; çıkışta `khonshu_diagnostic.log` oluşur. Logları paylaşmadan önce kişisel bilgileri kontrol edin.

## Test kapsamı
Windows GUI EXE yeniden derlendi; 187 mevcut otomatik test (PE/ikon, kayıt ve sohbet dahil) geçti. Gerçek Windows masaüstü açılışı burada test edilemedi; ilk cihaz testi gereklidir. Orijinal sorun kesin olarak ancak cihaz loguyla doğrulanabilir. Bu EXE imzasız test derlemesidir.
