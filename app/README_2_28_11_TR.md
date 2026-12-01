# Virtual Khonshu 2.28.11 — Lunar Refinement

2.28.10 Lunar Alerts tabanından güncellendi. Mevcut Windows başlatıcısı ve kayıt taşıma sistemi korundu. Önceki uygulamayı kapatın, kaydınızı yedekleyin, yeni ZIP'i ayrı klasöre açın. Virtual Khonshu.exe ile başlatın (bağımsız EXE henüz doğrulanmadı).

- F11 veya Settings (F3) → Appearance → Fullscreen (F11): pencere/tam ekran geçişi. Mantıksal 1024×760 alanı SDL SCALED ile korumayı hedefler. Moon Shade'e geçerken pencere moduna döner. Gerçek Windows testi gerekli.
- İlk kullanım rehberi: üç kısa sayfa, Next/Done veya Skip (Enter/Esc). Tamamlama/atlama kalıcı kayda işlenir. Eski kayıtlar ilk kez yüklenirken rehber otomatik gösterilmez; daha önce başlanmış rehber tamamlanmadıysa yeniden gösterilebilir.
- Ana sahne hover hareketi: ±4 yerine ±8 piksel, 9 yerine 17 farklı konum. Still seçeneği korunur.
- Moon Shards: mevcut kristal simge 19 px; sade 15 pt sayı, süslü çerçevesiz gösterim. Bazaar fiyatları ve ödüller değişmedi.
- Başlık: orijinal panorama kaynağından orantılı bir crop, ayrı PNG. Eski başlık dosyasına dokunulmadı.
- Oracle: ilk günlük okumada 1,8 s gümüş/lapis parçacık ve ince yörünge efekti; tekrar okumada yeni hak/efekt yok. Uzun metinler kaydırılabilir.
- Blessing: 1,4 s sıcak altın halkalar ve yükselen parçacıklar. İkisi de onaylı sprite üzerinde kodla çizilen geçici taslaklar; yeni karakter GIF'i değiller. Settings → Appearance → Oracle / Blessing effects ile kapatılabilir.
- 2.28.10 Moon Shade balonları, kısa uyarı sesi, görev sıralaması ve hatırlatma varsayılanları korunur. Windows sistem bildirimleri kapalı kalır.

## Doğrulama
262/262 unittest başarılı (Xvfb; mevcut mock testleri ve gerçek Tk testleri). Python kaynakları derlendi. Bu çalışma ortamında Pygame modülü bulunmadığı ve paket yükleme ağı erişilemediği için gerçek Pygame/Windows ekran testi yapılmadı. Tam ekran, efektler, görsel metin yerleşimi ve Windows EXE kullanıcı testi gerektirir. BUILD_STANDALONE.bat mevcut, bağımsız paket oluşturulmadı. Ollama harici bağımlılıktır.
