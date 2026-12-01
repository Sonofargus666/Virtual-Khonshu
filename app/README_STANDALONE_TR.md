# Virtual Khonshu — bağımsız Windows dağıtımı

Bu belge PyInstaller ile üretilen **Standalone Windows x64** paket içindir. ZIP'in tamamını yerel, yazılabilir bir klasöre çıkarın; `Virtual Khonshu.exe` dosyasını çift tıklayın. EXE'yi yanındaki DLL ve kaynaklardan ayırmayın. Bu dağıtımda ayrı Python, Pygame, Pillow veya Tcl/Tk kurulumu gerekmez. Bu ifade yalnızca Windows'ta başarılı şekilde üretilmiş standalone paketi için geçerlidir, kaynak ZIP'teki eski tip başlatıcı için değil.

Tam AI sohbeti için yerel Ollama ve uygun model ayrı gereksinimdir. Uygulamanın mevcut çevrimdışı/yedek cevap davranışı korunur. Model dosyaları bu pakete dahil edilmez.

Önceki sürümü normal şekilde kapatın; kayıtları yedekleyin. Yeni sürüm kardeş `Virtual_Khonshu*` klasörlerinden uygun eski kaydı otomatik taşır; gerekirse eski `khonshu_state.json` dosyasını yeni klasöre kopyalayın. Mevcut kayıt dosyasını silmeyin. Bir sürümün EXE'sini çalıştırırken başka sürüm açık olmamalıdır.

Sorun varsa `khonshu_error.log`, `khonshu_smoke_test.json` ve Windows sürümünü paylaşın. Derleme sonrası otomatik smoke testi yalnızca paketlenen bileşenleri doğrular; temiz Windows makinesinde gerçek uygulama açılışı, Moon Shade pencere odağı, hatırlatma ve uyumluluk testleri ayrıca yapılmalıdır.
