# Virtual Khonshu 2.22 — Son of the Moon (context patch)

**Ne düzeldi?** `Your beloved son is tired.` cümlesinden hemen sonra `Who am I?` dediğinde, Khonshu ilk konuşmaya bağlanarak `My beloved son...` diye yanıt verir. `Who am I to you?` / `What am I to you?` varyantları da desteklenir. Bu yalnızca aynı sohbetin yakın bağlamına özeldir; kalıcı kişisel kimlik kaydı değildir.

Başka bir konu açıldığında bu hitap kendiliğinden taşınmaz. Model yanıt veremese bile ilgili takip sorusu güvenilir biçimde cevaplanır.

**Değişmeyenler:** 2.21'deki onaylı tapınak ve karakter görselleri, ikonlar, İngilizce metinler, Moon Shade, bildirim balonları, yazı sesleri, kahve ayarları ve mevcut 6 turluk oturum limiti. Hiçbir PNG/WAV yeniden üretilmedi.

**Kurulum:** ZIP'i ayrı klasöre ayıkla ve `KHONSHU_2_BASLAT.bat` çalıştır. Her yeni sürümde ilerleme sayacı sıfırdan başlar; ses ve kahve gibi tercihler önceki sürümden gelebilir. Oturum hafızası uygulama her açıldığında sıfırlanır, dolayısıyla iki test mesajını aynı açılışta peş peşe yaz.

**Kontrol:** `py -m unittest discover -p 'test_*.py'` komutuyla otomatik testleri çalıştırabilirsin.

Windows'ta Pygame/Ollama uçtan uca çalışması bu paket oluşturma ortamında doğrulanmadı; testler Python düzeyindedir.
