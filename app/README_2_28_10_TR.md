# Virtual Khonshu 2.28.10 — Lunar Alerts

2.28.9 Critical Hotfix üzerine eklenmiştir.

- Moon Shade yeni konuşma balonunda 0,4 saniyelik özgün, iki tonlu uyarı sesi çalar. Ses ana Pygame sürecinde bloklamadan oynatılır; balonun sonraki sayfalarında tekrar çalmaz. Settings (F3) → Audio altında Moon Shade alert, Alert volume (%) ve Preview alert mevcut. Varsayılan ses %40.
- Yeni Duties görevi listenin başına eklenir, panel başa kayar. Varsayılan hatırlatma süresi 15 dakika; 0 kapatır. Eski görevlerin süreleri ve sıralaması değişmez. Tamamlanan görevlerin hatırlatmaları durur.
- Dynamic modun kasıtlı duraklamaları kaldırıldı. Gentle ve Dynamic için hedef 25 ms (40 Hz) güncelleme; gerçek kare hızı sisteme bağlı. Still modu hareketsiz kalır. Orijinal sprite korunur.
- Windows bildirimleri kapalı. Mevcut bağımsız EXE derleme betiği korunmuştur; gerçek Windows derlemesi/odak testi ve ses donanımı testi yapılmadı. Python/Pygame ayrıca kurulu olmayan bilgisayar için eski başlatıcı tek başına yeterli değildir.

Test: 257/257 unittest, Linux/Xvfb (Tk çocuk süreç testi dahil); ses yönlendirme ve WAV biçimi test edildi, gerçek ses oynatımı doğrulanmadı. Önceki kilitli dosyalar SHA256 ile doğrulandı.
