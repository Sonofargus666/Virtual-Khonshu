# Virtual Khonshu 2.27 — Moon Theatre / Papyrus of Thebes

## Açılış
1. Eski Khonshu'yu tamamen kapatın.
2. ZIP'i eski sürüm klasörünün yanına ayıklayın. Klasör adlarını değiştirmeyin; ilk açılışta kayıtlar önceki sürümden kopyalanır.
3. `Virtual Khonshu.exe` ile açın. Python, requirements.txt içindeki paketler ve Ollama qwen2.5:3b gerekir. EXE imzasız bir Windows x64 GUI başlatıcısıdır, bağımsız kurulum paketi değildir.
4. Açılmazsa `KHONSHU_TANI.bat` veya `khonshu_launcher.log` ile teşhis edin.

## Ana ekran
Seçilen 05 — Moon Theatre düzeni: merkezde orijinal tapınak ve bağımsız Khonshu sprite'ı, kısa mesajlarda küçülen diyalog alanı, uzun cevaplarda kaydırma, Send butonu, tek satır sade ikonlu menü. More sağdan açılır ve History, Notes, Bless, Pray, Judge, Status ve Quit içerir. F1–F5 ve önceki klavye kısayolları korunur.

## F3 — Settings
- Appearance: ana ekran hareketi ve görev listesinin papirüs renkleri.
- Moon Shade: boyut, opaklık, hareket, otomatik/sol/sağ yön, always-on-top.
- Chat & Oracle: Plain/Mythic English, Oracle dili; mevcut uyarlanabilir cevap uzunluğu ve günlük tek Oracle hakkı.
- Notifications: genel bildirim süresi, kahve süresi, kişiye özel görevler ve hatırlatıcılar ekranına erişim.
- Audio: açılış ve yazı efektleri, ayrı ses seviyeleri ve önizleme.
- Data: geçmiş ve not yönetimi, ilerleme sayaçları için onaylı sıfırlama.

Moon Shade sağ tık menüsünde boyut, saydamlık, yön, hareket ve katman değiştirilebilir. Otomatik yön ana ekran genişliğine göre hesaplanır; orta noktada küçük tolerans vardır. Çoklu monitör başına ayrı yön hesabı henüz yok. Yön değiştirme ve küçültme orijinal sprite'ın çalışma zamanı kopyasıyla yapılır. Orijinal görseller yeniden çizilmemiştir. 

## Kapsam
Bu bir arayüz ve ayar güncellemesidir. Yeni Focus zamanlayıcısı, Moon Shards, kozmetik mağaza, papirüs yakma ve asa vurma animasyonu, tam Türkçe sohbet/arayüz ve astronomik dolunay ödülleri henüz uygulanmadı. Eski Focus işlemi korunur. Görev hatırlatmaları için uygulama açık olmalıdır.

## Doğrulama
201 otomatik test geçti (Tk testleri dahil; eski sürümün yerleşim ve sürüm numarası testleri yeni tasarıma güncellendi). Pygame bu ortamda mevcut olmadığından ana grafik pencere, Windows EXE açılışı, gerçek Windows şeffaflığı, görev çubuğu ve Ollama yanıtları cihaz üzerinde doğrulanmadı.
