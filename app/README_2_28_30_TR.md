# v2.28.30 — Divine Awakening (Windows beta)

İlk normal açılışta yerel AI seçim penceresi açılır. F3 > Chat & Oracle > Local AI setup ile tekrar erişilebilir. İndirme yalnızca kullanıcı onayından sonra başlar. Light (Qwen2.5 1.5B, model ~986 MB), Balanced (Qwen2.5 3B, model ~1.9 GB), mevcut yerel Ollama (desteklenen model kurulu olmalı) veya offline diyalog. Motor Windows x64 resmi Ollama v0.40.14 arşivi (~1.6 GB), GitHub release SHA-256 değeri sabitlenmiş ve doğrulanıyor; model Ollama pull API'siyle indirilir. Minimum 12 GiB boş yer kontrol edilir. RAM'e göre öneri yapılır; GPU seçimi Ollama'ya bırakılır. İlk kurulum için internet gerekir.

AI ve tercih dosyaları `%LOCALAPPDATA%\VirtualKhonshu\local_ai` altında. Taşınabilir motor yönetici yetkisi veya Windows hizmeti gerektirmeyecek şekilde tasarlandı. Yalnızca localhost üzerinde ayrı portta çalışır; cloud özelliği kapalı. Normal çıkışta uygulamanın kendi başlattığı işlem ağacı kapatılır; önceden açık olan Ollama'ya dokunulmaz. Beklenmedik sistem/uygulama çöküşünde süreç temizliği Windows üzerinde ayrıca test edilmeli. Başarısız indirme/kurulumda offline diyalog mümkündür, önceki tercih korunur. İptal edilen modelin kısmi cache'i kalabilir. AI çıktıları yanlış olabilir.

Kişisel kayıtlar, eski kullanıcı bakiyesi ve kozmetikleri korunur; yeni kullanıcı 100 Moon Shards ile başlar. Kaynak ZIP paylaşılabilir temiz seed içerir. ART LOCK: önceki sürümün manifestteki tüm görsel/ses varlıkları değiştirilmedi.

Geliştirici: Windows x64 üzerinde ZIP'i çıkar, `BUILD_SINGLE_EXE.bat` çalıştır. Yalnız başarılı derleme sonrası `single-exe-output/<tarih>/share/Virtual_Khonshu_2_28_30_Windows_x64.exe` dosyasını paylaş. Klasördeki küçük `Virtual Khonshu.exe` sadece kaynak launcher'ıdır, bağımsız EXE değildir. Son kullanıcı için Python, terminal, Ollama ayrı kurulumu planlanmamaktadır. Windows imzası yok. Gerçek Windows derleme, AI indirme, GPU performansı, kapanış ve temiz bilgisayar testi henüz yapılmadı. Kaynak bir beta sürümdür.

Kaynaklar: https://github.com/ollama/ollama/releases/tag/v0.40.14 ; https://ollama.com/library/qwen2.5 . Motor/model dosyaları ZIP'e dahil değildir, kendi lisans koşullarına tabidir.
