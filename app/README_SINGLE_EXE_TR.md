# Virtual Khonshu 2.28.30 — Single EXE build

Bu kaynak paketi Windows x64 üzerinde tek EXE üretmek için hazırlanmıştır. Henüz derlenmiş tek dosyalık EXE değildir.

## Geliştirici (bir kez)
1. ZIP’i tamamen çıkar. Windows x64 üzerinde Python 3.11/3.12/3.13 ve derleme bağımlılıklarının indirilmesi için internet gerekir.
2. `BUILD_SINGLE_EXE.bat` dosyasını çalıştır. Testler ve PyInstaller derlemesi tamamlanmadan dosya paylaşma.
3. Başarılıysa `single-exe-output/<tarih>/share/Virtual_Khonshu_2_28_30_Windows_x64.exe` dosyasını arkadaşlarına gönder. Yalnızca bu EXE gerekir.

## Alıcı
EXE’yi çift tıkla. Python, Pygame, DLL veya ZIP gerekmez. İlk açılışta geçici dosyalara çıkarma nedeniyle bekleme olabilir. İlk açılışta isteğe bağlı yerel AI kurulumu sunulur; ayrıca Ollama kurmak gerekmez. İnternet ve yeterli disk alanı gerekir. Offline diyalog da kullanılabilir. İmza yoktur; Windows uyarı gösterebilir. Yalnızca güvenilir kaynaktan alınan dosyayı çalıştır.

Yeni kullanıcı 100 Moon Shards, boş sohbet/görev kayıtları, kilitli kozmetikler ve orijinal görünümle başlar. Kayıtlar `%LOCALAPPDATA%\VirtualKhonshu` içinde saklanır. Önceden mevcut kayıtlar korunur.

Derleme scripti yalnızca RELEASE_ASSETS.json içindeki kaynakları paketler, temiz seed'i doğrular, iki ayrı EXE açılış testi yürütür ve raporları dağıtım klasörü dışında tutar. Gerçek temiz Windows makinesinde son kullanıcı testi ayrıca yapılmalıdır.
