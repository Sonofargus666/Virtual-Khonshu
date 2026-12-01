# Virtual Khonshu 2.28.5 — Inline Duties
Önceki sürümü tamamen kapatın; ZIP'i eski sürümün yanındaki ayrı klasöre ayıklayın ve Virtual Khonshu.exe dosyasını çalıştırın. Python, Pygame, Pillow, Ollama gereklidir. Önceki kayıtlar mevcut sürüm aktarımıyla korunur.

- Duties (F4) artık ana ekranın sohbet alanının yerinde açılır; tapınak, Khonshu ve alt menü aynı kalır. Talk'a tıklayarak sohbete, Esc ile ana konuşma paneline dönün.
- + Add ile görev ekleyin, görev başlığını veya dakika hücresini tıklayarak düzenleyin. 0 dakika hatırlatmayı kapatır. Enter/Save kaydeder, Esc/Cancel vazgeçer. Satır okları sıralar; × iki kez tıklanırsa siler. Liste dikey kayar.
- İlk tamamlamada +10 MS ve onaylanmış sekiz karelik yakma animasyonu aynı ana sahnede görünür. Tamamlanan görev listede üstü çizili kalır. Önceki kozmetikler animasyon bitiminde geri gelir. Settings > Appearance animasyonu kapatabilir. Judge değişmedi.
- Timed reminders ve Notifications eski yardımcı panellere erişimi korur. Bazaar, Moon Shards göstergesi, tüm onaylı arka plan ve sprite dosyaları değişmedi.

225 otomatik test (Tk testleri Xvfb dahil) başarılı. Pygame kurulu olmadığından ana ekranın gerçek çizimi, Windows EXE ve Ollama çalışma testi bu ortamda yapılamadı.
