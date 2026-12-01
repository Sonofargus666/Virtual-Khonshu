# Virtual Khonshu 2.23 — Memory of the Moon

Bu sürüm **2.22 Son of the Moon** üzerine kuruludur. Onaylı Khonshu karakteri, pelerini, şeffaf Moon Shade, tam ay ve Anubisli tapınak, ikonlar, üst başlık, müzik/ses efektleri **değişmedi**. Görsel dosyaları yeniden üretilmedi. Kontrol özetleri `LOCKED_ASSET_SHA256.json` dosyasında.

## Yenilikler

- **SESSION 0/12:** Son 12 karşılıklı konuşma turu (24 mesaj) hatırlanır. Bu bir mesajlaşma limiti değildir.
- 13. turdan başlayarak, kapasiteden çıkan eski user/Khonshu konuşmaları kısa ve sınırlı *oturum notları* hâline gelir. Bu notlar ikinci bir Ollama isteğiyle değil, yerel metin kısaltmasıyla hazırlanır. En fazla 10 eski değişim tutulur; daha eskiler silinir.
- Eski notlar yalnızca ilgili **recall** sorularında kullanılır. Bağımsız sorular ve "New topic" geçmişi otomatik taşımayacaktır.
- Qwen erişilemezse ve gerçekten ilgili eski notlar varsa Khonshu önceki mesajını alıntılayabilir; yeni bir anı uydurmaz.
- `Who am I?` / "beloved son" takip sorusu, şiir teklifini kabul etme akışı ve English-only karakteri korunur.
- `SAVED FACTS 0/8`: Yalnızca *Remember this for our conversation: ...* ile açıkça kaydettirdiğin notlar aynı sürümde uygulamayı tekrar açınca da kalır.

**Gizlilik / sınırlar:** Konuşma özeti yalnızca yerel `khonshu_state.json` dosyasına yazılır, uygulama yeniden başladığında silinir. `H` tuşuna iki kez basınca hem geçici geçmiş/özet hem de açıkça kaydedilmiş notlar silinir (ilerleme puanları korunur). Sistem parolaları ve erişim anahtarlarını özet olarak saklamamaya çalışır; yine de gizli bilgileri sohbete yazmamanı öneririz. Bu, sınırsız ya da kusursuz semantik hafıza değildir.

## Windows kurulumu

1. `Virtual_Khonshu_2_23` klasörünü ZIP'ten ayıkla ve eski sürümlerin **yanına** koy.
2. `KHONSHU_2_BASLAT.bat` dosyasını çalıştır. Python paketleri yoksa bir kez `py -m pip install -r requirements.txt` çalıştır. Ollama'nın `qwen2.5:3b` modeli önceden yüklüyse tekrar indirilmez.
3. Yeni sürümde Devotion, Discipline, Pray ve diğer ilerleme sayaçları **0** ile başlar. Aynı 2.23 sürümünde yeniden açınca ilerleme korunur. Ses/coffee/Moon Shade tercihleri eski sürümden aktarılabilir. `SESSION` her açılışta 0/12'dir.

## Önerilen manuel test

Aynı uygulama oturumunda, önce `Remember this for our conversation: my project is BLACK MOON and code is 731` yaz. Sonra normal 12 sohbet turu geçir, ardından `What was my project code earlier?` diye sor. İlgili geçmişi yakalayıp cevaplamalıdır. Notun geçici özet ile farkını görmek için aynı testi `Remember this...` olmadan bir sonraki oturumda dene: uygulama yeniden açıldıktan sonra eski geçici özet hatırlanmamalıdır.

**Not:** Gerçek Windows + Pygame + Ollama çalışması bu geliştirme ortamında uçtan uca doğrulanamadı. Otomatik testler Python düzeyindedir. Pencere veya Ollama hatasında `SHOW_ERROR_LOG.bat` kullanılabilir.

## Geliştirici testleri

`py -m unittest discover -p "test_*.py"`
