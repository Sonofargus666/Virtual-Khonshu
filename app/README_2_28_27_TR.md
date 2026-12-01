# Virtual Khonshu 2.28.27 — Private Profile / Wardrobe Beta

## Değişiklikler
- Ritual Energy: 30 dakikada 1 puan azalır (saatte 2), uygulama kapalıyken de hesaplanır. Pray +10; aralık 0–100. Devotion, Discipline ve Moon Shards kaybolmaz. Eski kayıtta zaman damgası yoksa sayaç bu sürüme ilk geçişte başlar.
- Windows X ve Quit artık uygulamayı kapatır. Minimize ve Moon Shade düğmesi masaüstü modunu açmayı sürdürür. App-owned Moon Shade worker ve IPC kuyrukları kapanışta temizlenir; başka uygulamalara veya Ollama servisine müdahale edilmez.
- Windows kayıt ve hata günlüğü konumu: `%LOCALAPPDATA%\VirtualKhonshu`. Eski yerel kaydı ilk kullanımda taşıma desteği vardır. Eski klasörlerdeki kayıtlar silinmez. Yeni kullanıcı, önceki yerel kayıt yoksa sıfır profille başlar.
- Dağıtım betiği, temiz seed'i ve yalnızca açıkça listelenmiş runtime asset'leri paketler; canlı state/log dosyaları dağıtıma alınmaz. Tanılama çalışmaları gerçek profili yüklemez veya kaydetmez.
- Windows CompanyName: Argus. Kaynak launcher PE sürüm bilgisi ve PyInstaller build ayarları güncellendi. Bu kod imzası değildir; Windows imzalı yayıncı uyarısını değiştirmez.
- Wardrobe beta: Beş pelerin, kareye özel renk maskesiyle mevcut Focus, Coffee Spawn, Scarab Companion, Divine Dismissal, Staff Strike, Papyrus Burn, Oracle ve Blessing karelerine çalışma anında uygulanır. Orijinal GIF ve PNG dosyaları değiştirilmedi. Asa, takı ve efekt katmanlarının animasyon entegrasyonu henüz tamamlanmadı. Görsel son onay ve Windows canlı testi bekleniyor.

## Kullanım
Önce eski sürümde Quit'i kullanın. ZIP'i ayrı klasöre çıkarın. Mevcut Python/Pygame ortamınızla `KHONSHU_2_BASLAT.bat` veya kaynak launcher `Virtual Khonshu.exe` kullanın. Kaynak launcher bağımsız EXE değildir. Windows standalone için `BUILD_STANDALONE.bat` gerekir.

Kişisel kayıtları saklamak için mevcut yerel kayıtları silmeyin. Başkalarıyla yalnızca temiz dağıtım ZIP'ini paylaşın; eski çalıştırılmış uygulama klasörünü veya LocalAppData klasörünü paylaşmayın.
