# Virtual Khonshu 2.26.3 — Silent Launcher

## Başlatma (Windows 10/11, x64)
1. Önce eski Khonshu'yu Q / Quit ile tamamen kapatın. Moon Shade'i de kapatın.
2. ZIP'in tamamını eski sürüm klasörünün yanına ayıklayın. EXE'yi tek başına taşımayın.
3. `Virtual Khonshu.exe` dosyasına çift tıklayın. Yeni başlatıcı Windows GUI türündedir; `pythonw.exe` kullanır. CMD veya PowerShell penceresi açması amaçlanmamaktadır. Kurulum dosyalarını silmez, yönetici izni istemez, otomatik yazılım indirmez.
4. Windows görev çubuğunda mevcut Khonshu ikonu kullanılır. Moon Shade seçilince ana pencere küçültülür; görev çubuğundaki ana pencereyi geri açmak da Moon Shade'i gizler. Masaüstü kısayolu isterseniz EXE için normal Windows kısayolu oluşturabilirsiniz. Görev çubuğuna sabitleme davranışı Windows üzerinde test edilmemiştir.
5. Önceki kayıtlar aynı üst klasördeki en son gerçek kayıttan aktarılır. Önceki klasörü silmeyin. Yeni ZIP kişisel kayıt içermez.

Bu bağımsız, tüm Python/Ollama bağımlılıkları paketlenmiş bir EXE değildir. Bilgisayarda Python 3, mevcut Python paketleri ve Ollama gerekir. Eski sürüm zaten çalışıyorsa genellikle yeniden kurulum gerekmez. İlk kurulum gerekiyorsa terminalde (yalnızca kurulum için):

    py -3 -m pip install -r requirements.txt
    ollama pull qwen2.5:3b

Ollama çalışır durumda olmalıdır; çevrimdışı cevaplar daha kısıtlıdır. Model değişmemiştir. Başlatıcı imzasız bir yerel test derlemesidir; Windows SmartScreen veya kurum politikaları uyarı verebilir. Kaynak kodu `launcher_source/` içindedir. Kurumsal cihazda izin gerektiren durumda BT yöneticinizle görüşün.

## Cevap uzunluğu
- Kısa sorular veya açıkça kısa cevap isteyen mesajlar: 128 token üretim bütçesi.
- Normal sorular: 360 token.
- Açıklama, karşılaştırma, örnek veya adım adım yardım isteyen sorular: 800 token, en fazla 3600 karakter.
- Dil stili (Plain / Mythic English) ayrı kalır. Uzun cevap daha karmaşık kelimeler kullanmak zorunda değildir.
- 12 turluk hafıza korunur; uzun cevapların F1 arşivindeki eski 1200 karakter kesilmesi giderildi. Son cevapların takip bağlamına daha fazla metin aktarılır.
- Uzun metinlerde yazı animasyonu daha hızlıdır; Space/Tab veya cevap alanına tıklama ile atlanabilir. Fare tekeri ile kaydırın. F1 tam metni gösterir. Uzun Qwen cevaplarının oluşması daha uzun sürebilir.
- Üretim bütçeleri hedef değil üst sınırlardır; gerçek yanıt uzunluğu ve içeriği Qwen'in üretimine bağlıdır.

## Örnek kontroller
1. `Hi, Khonshu.` — kısa selamlama.
2. `Explain how an electric motor works in plain English, step by step, with an example.` — daha ayrıntılı açıklama.
3. `Explain gravity in one sentence.` — tek cümle.
4. `Tell me more about your last answer.` — son bağlamı genişletme.
5. F1: uzun cevabın tamamını görüp kopyalayın.
6. Moon Shade'e geçin, görev çubuğundaki ikondan ana pencereye dönün.
7. F4: var olan özel süreli görev ve saatli hatırlatıcıları kontrol edin.

## Hata ayıklama
Normal kullanım için EXE; eski `KHONSHU_2_BASLAT.bat` yalnızca görünür terminalle hata ayıklamak içindir. BAT eski Khonshu süreçlerini kapatabilir; önce kayıtları kaydetmek için Q ile çıkın. `khonshu_launcher.log` başlangıç çıktısını, `khonshu_error.log` uygulama hatalarını yerel olarak tutar. Log paylaşmadan önce kişisel metinleri kontrol edin.

## Doğrulama
187 Python otomatik test başarılı (177 eski + 10 yeni). PE x64 Windows GUI başlığı ve gömülü 7 ikon kaynağı dosya düzeyinde doğrulandı. Gerçek Windows çalıştırması, görev çubuğu davranışı ve gerçek Ollama yanıtları burada test edilmedi; ilk cihaz testi gereklidir. Onaylı görsel/ses dosyaları değişmemiştir. Görev, Oracle, ses, boyut, saydamlık ve eski zamanlayıcılar korunmuştur.
