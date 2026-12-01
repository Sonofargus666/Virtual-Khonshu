# Virtual Khonshu 2.28.6 — Unified Theatre

Ana ekranın mevcut sahnesi, dock menüsü ve onaylı görseller korunmuştur. Talk, Duties, History (F1), Notes (F2), Settings (F3), Oracle (F5), Bazaar ve Timed reminders ana ekranın alt panelinde açılır. Talk veya Escape ile panelden çıkın. Paneldeki oklar ve fare tekerleği ile dikey gezinme; kategori oklarıyla Settings ve Bazaar kategorilerini değiştirin. Bazaar önizlemesi mevcut karakter sahnesindedir; satın alma ayrı düğme ile gerçekleşir.

Windows toast bildirimleri kaldırılmıştır. Ana ekran açıkken üstte küçük bir bildirim bandı sırayla gösterilir; Moon Shade aktifken kendi konuşma balonu kullanılır. More > Notices ana ekrana iletilen son 100 bildirimi oturum boyunca gösterir. Hatırlatıcı süreleri korunur. Moon Shade sağ tık menüsü ayrı masaüstü modu için korunmuştur.

Judge için asa animasyonu yoktur. Papirüs yakma animasyonu önceki haliyle kalır.

Kurulum: eski uygulamayı kapatıp bu klasörü önceki sürümün yanına ayıklayın. Virtual Khonshu.exe ile başlatın. Python, Pygame, Pillow ve Ollama gereklidir. Yeni sürüm önceki kayıtları mevcut taşıma mekanizmasıyla okur.

Test: 234 unittest başarılı (Xvfb altında; yeni Pygame panel çizimleri ve tıklama alanları taklit nesnelerle sınandı). Windows EXE, gerçek Pygame render ve Ollama bu ortamda çalıştırılmadı.
