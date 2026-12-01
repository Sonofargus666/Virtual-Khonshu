# Virtual Khonshu 2.26.5 — Thebes Interface

- Üstteki dokuz kısayol artık fare ile tıklanabilir; mevcut klavye kısayolları korunur.
- History, Notes, Settings, Duties, Scheduled Reminders, Audio Effects ve Daily Oracle pencereleri Thebes temasını paylaşır. Uygulama içi onay ve düzenleme diyalogları da aynı paleti kullanır. Windows sistem başlık çubuğu ve işletim sistemi uyarıları yerel görünümlerinde kalabilir.
- Oracle açıldığında aynı gün için kaydedilmiş sözü temalı pencerede gösterir; hak sistemi değişmedi.
- 2.26.4 başlatıcı düzeltmesi, önceki özellikler ve onaylı görseller korunur. Yeni EXE için Python, Pygame ve Ollama yine gereklidir.
- Eski sürümü tamamen kapatın. Yeni ZIP'i eski sürüm klasörünün yanına ayıklayın ve Virtual Khonshu.exe'yi çalıştırın. Kayıtlar mevcut aktarım mekanizmasıyla taşınır. Başlangıç sorunu olursa khonshu_launcher.log dosyasını inceleyin veya KHONSHU_TANI.bat kullanın.

## Test kapsamı
193 otomatik test 1440×1000 ve 1366×768 sanal Linux/X11 ekranlarında başarılı. Gerçek Tk pencereleri, görev ekleme, aralık düzenleme diyaloğu ve tamamlama tıklaması çalıştırıldı. Pygame ana ekranı bu ortamda Pygame kurulu olmadığı için çalıştırılmadı; kısayol hitbox geometrisi ve dispatch bağlantısı test edildi. Windows EXE biçimi ve gömülü ikonlar doğrulandı; gerçek Windows açılışı ve görev çubuğu davranışı doğrulanmadı. Başlatıcı imzasızdır.
