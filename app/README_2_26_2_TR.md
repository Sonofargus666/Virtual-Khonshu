# Virtual Khonshu 2.26.2 — Custom Moon Duties

Eski sürüm klasörünün yanına ayıklayın. KHONSHU_2_BASLAT.bat ile başlatın.
Kayıtlar yeni sürüm klasörüne ilk açılışta aktarılır; önceki klasör saklanır.
Python ve Ollama kurulumunuz korunur. Yeni Windows yönetici izni gerekmiyor.

## F4 / DUTIES
- Görev başlığını yazın. Every alanına özel dakika sayısını girin (0 = kapalı, 1–43200 dakika). Hazır seçenekler de var.
- Add task ile ekleyin. Reminder ve Next reminder sütunları ayrı süreyi ve sıradaki zamanı gösterir.
- Eski bir görevi seçip Reminder interval… ile süresini değiştirin. Yeni süre düzenleme anından itibaren işler.
- Görevi tikleyince gelecekteki tekrarlar durur; sıradaki açık görevin adıyla bildirim gelir. Tekrar açarsanız kendi aralığı yeniden başlar.
- Scheduled reminders… önceki tek seferlik/günlük/haftalık saatli hatırlatıcı arayüzünü açar. Sohbetten doğal dil komutları da korunur.
- General notifications… yalnızca rastgele genel Khonshu mesajlarını ayarlar. -1 eski rastgele 15–30 dakika, 0 kapalı, pozitif değer özel dakika aralığı. Görev ve kahve hatırlatıcıları bundan bağımsızdır.

Zamanlayıcılar açık uygulamada saniyede bir kontrol edilir. Bilgisayar uyuyorsa veya uygulama kapalıysa bildirim gönderilemez. Yeniden çalışınca gecikmiş her açık görev için bir bildirim oluşturulur; kaçırılan tüm tekrarlar tek tek gönderilmez. Moon Shade konuşma balonları sırayla gösterilir; gerçek gösterim zamanı kuyruktan dolayı biraz gecikebilir. Önceden kuyruğa giren bir mesaj, görev tamamlanınca geriye dönük iptal edilmez.

## Kontroller
177 unittest başarılı; Tk arayüzü Linux sanal ekranda görev ekleme/düzenleme, süre değiştirme, tamamlama/yeniden açma, genel bildirim ayarı ve saatli hatırlatıcı oluşturma için denendi. Windows şeffaf pencere, gerçek ses ve sistem bildirimi bu ortamda çalıştırılmadı. Onaylı PNG dosyalarının içerikleri aynıdır.
