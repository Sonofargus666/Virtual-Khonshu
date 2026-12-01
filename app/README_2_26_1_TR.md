# Virtual Khonshu 2.26.1 — The Daily Ritual

2.26 Moon Duties üzerine bakım ve kullanım güncellemesi. Onaylı görseller ve mor kenar düzeltmesi korunmuştur.

## F5 — Günlük tek Oracle hakkı
- ORACLE 1/1 ilk açılış hakkını, ORACLE 0/1 bugünkü hakkın kullanıldığını gösterir.
- İlk tıklama sözü ve tarihi kaydeder. Sonraki tıklamalar yalnızca aynı sözü gösterir; yeniden açmak veya Oracle dilini değiştirmek yeni hak vermez.
- Bilgisayarın yerel takviminde yeni gün başlayınca hak yenilenir. 2.26'da hak kullanımı kaydedilmediğinden güncellemeden önceki kullanım bilinmez.
- Yeni dil seçimi bir sonraki günlük sözde geçerli olur. Sözler yerel ve çevrimdışıdır.

## F4 — Moon Duties / Task Checklist
- Serbest metinle görev ekle (Add task). 200 görev kapasitesi, zamanlı hatırlatıcılardan ve AI hafızasından bağımsızdır.
- Done sütunundaki kutuya tıkla veya seçili göreve Space bas: görev üstü çizili olarak tamamlanır. Tekrar tıklamak görevi yeniden açar.
- Her yeni tamamlamada sıradaki açık görevin adıyla kısa, bağlama özel bildirim gelir. Son görev tamamlandığında tek bir tamamlanma mesajı gelir. Yeniden açma bildirim üretmez.
- Edit, Delete, Move up/down ile düzenle, sil ve sırala. Görevler ve tamamlanma durumları kaydedilir.
- Scheduled reminders düğmesi önceki tek seferlik/günlük/haftalık zamanlı hatırlatıcı panelini açar. Hatırlatıcılar uygulama açıkken çalışır.
- Bildirimler önceki ortak kuyruğa gider: ana pencere açıksa masaüstü bildirimi, Moon Shade açıksa konuşma balonu. Uzun görev adları küçük balonda kısalabilir; tam metin görev listesindedir.
- Görev bildirimleri yerel şablonla hazırlanır; AI çağrısı veya yeni Windows yetkisi gerekmez.

## F3 — Audio effects…
- Opening sound ve Dialogue typing effects için ayrı ON/OFF kutuları, %0–100 ses seviyesi ve Preview.
- Ayarlar yerel kayda yazılır. %0 sessizdir. Windows'un kendi sistem/bildirim sesleri bu ayardan bağımsızdır.

## Kurulum ve test
1. Eski `Virtual_Khonshu_2_26` klasörünü koruyup yeni ZIP'i aynı üst klasöre ayıkla.
2. `Virtual_Khonshu_2_26_1/KHONSHU_2_BASLAT.bat` ile aç. Python/Pygame/Pillow ve Ollama gereksinimleri değişmedi.
3. F5'e iki kere bas; dil değiştirip yeniden aç ve aynı sözün korunduğunu kontrol et.
4. F4'e iki görev ekle, ilkini tikle. Sıradaki görevin bildirimini kontrol et. Sonuncuyu tikle, ardından ilk görevi yeniden aç.
5. F3 > Audio effects ile iki sesi farklı seviyelerde dinle, uygulamayı yeniden açıp ayarları kontrol et.

164 otomatik regresyon ve yeni özellik testi başarılı. Linux sanal ekranında Tk arayüzü etkileşim testi başarılı (gerçek kutu tıklaması, üstü çizili durum etiketi, sonraki bildirim, yeniden açma, hatırlatıcı paneli, ses kaydırıcıları ve kaydetme). Windows'a özgü pencere, bildirim ve gerçek ses çıkışı burada doğrulanmadı. Görsel dosyalar SHA-256 ile doğrulandı. Paket kişisel kayıt dosyası içermez.

Tam Türkçe sohbet/arayüz henüz bu bakım sürümünde yoktur.
