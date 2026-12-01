# Virtual Khonshu 2.28.9 — Critical Hotfix (P0)

Bu kaynak dağıtımı 2.28.8 Bazaar Showcase üzerinden hazırlanmıştır. Yeni özellik veya tasarım değişikliği yerine P0 hataları ele alınmıştır.

## P0-01: Moon Shade
- Doğrulanan hata: standart balonun renk paleti üç değer döndürürken çizim dört değer bekliyordu. `ValueError` Tk animasyon callback'ini kesiyor, sonraki animasyon/balon güncellemelerini durdurabiliyordu. Dört değerli palet ile düzeltildi ve gerçek Tk testiyle doğrulandı.
- Windows pasif pet penceresinde `WS_EX_NOACTIVATE`, `WS_EX_TOOLWINDOW`, `SWP_NOACTIVATE` kullanılır; `root.lift()` kaldırıldı. Main Theatre yalnızca açık kullanıcı isteğinde foreground odak ister. Restore tespiti, önce minimize durumunu gözlemlemeye bağlıdır; tekrarlanan minimize işlemi önlenir.
- Balonlar tam görev adını korur; uzun metin üç satırlık sayfalara bölünür. Bir görevin tekrarları kuyrukta birleştirilir. Görev tamamlanınca/silinince/hatırlatma değişince eski balon iptal edilir. Ana ekrana geçişte gösterilmemiş mesajlar uygulama içi kuyruğa geri döner. Boyut ayarı balonu silmez.
- Tk parent komutları her döngüde en fazla 32 adet işlenir; aynı ayar tekrarlanırsa yeniden çizilmez. Callback hataları parent'a gönderilir ve hata günlüğüne kaydedilir.
- Düşük karakter boyutlarında balon okunabilsin diye şeffaf tuval genişliği 224 px tutulur; karakter boyut ayarı korunur. Balon yüksekliği için üstte yer ayrılır. Pet'in mevcut opacity ayarı hâlâ balona da uygulanır.
- Windows sistem bildirimleri kapalı kalır.

## P0-02: EXE
- Kaynak ZIP'teki `Virtual Khonshu.exe`, **yeniden derlenmiş Windows x64 GUI başlatıcısıdır**; tam bağımsız EXE değildir. Özel `runtime` klasörü, kurulu Python ve sanal ortamları arar; Pygame + Pillow + Tk import kontrolü yapar. `khonshu_launcher.log` ayrıntılı başlatma günlüğüdür. Başlatıcı Windows'ta çalıştırılmamıştır.
- `BUILD_STANDALONE.bat` / `build_standalone_windows.ps1`: Windows'ta PyInstaller onedir dağıtımı üretir; Python, Pygame, Pillow, Tcl/Tk ve görsel kaynakları pakete dahil etmeyi hedefler. Derleme makinesinde x64 Python 3.11/3.12/3.13 ve internet gerekir. Üretilen ZIP'i alan kullanıcıdan Python/Pygame kurulumu istenmez. EXE ve yanındaki DLL/kaynaklar birlikte tutulur.
- Betik, paketlenmiş EXE ile `--smoke-test` çalıştırmadan dağıtım ZIP'ini oluşturmaz. Test kaynakları, Pygame ve Tk başlangıcını ve spawned Moon Shade sürecini sınar. Bu ortamda PyInstaller/Windows runtime/Windows VM yoktu; bağımsız paket henüz üretilip doğrulanmadı. Tam yerel AI için Ollama/model hâlâ ayrı bağımlılıktır.

## Kurulum / mevcut kullanıcı
1. Eski Khonshu'yu normal şekilde kapat. `khonshu_state.json` dosyanı yedekle.
2. Kaynak hotfix ZIP'inin tamamını yazılabilir klasöre çıkar. Klasör adı `Virtual_Khonshu_2_28_9_Hotfix` olursa otomatik kardeş klasör migrasyonu devam eder.
3. Kendi mevcut Python/Pygame kurulumunda `Virtual Khonshu.exe` ile aç; hata varsa `KHONSHU_TANI.bat` ve log dosyalarını kullan. Kayıt silme/reset gerekmez.
4. Bağımsız paket için Windows derleme makinesinde `BUILD_STANDALONE.bat` çalıştır; başarılıysa `standalone-output` altında üretilen ZIP'i kullan. Derleme sırasında kaynak sürümünü arkadaşlarına bağımsız paket diye göndermemelisin.

## Windows üzerinde doğrulanacak kabul testleri
- Normal uygulamada yazı yazarken Moon Shade açık kalsın; görev hatırlatması ve diğer balonlar gelince aktif uygulama değişmesin.
- Always on Top açık/kapalı, sağ tık, sürükleme, küçültme, Alt+Tab ve tam ekran uygulama denemeleri.
- Duties'de test görevi oluşturup 1 dakika hatırlatma ver; Moon Shade'e geç. Görev adı görünmeli, uzun isim sayfalara ayrılmalı. Görevi tamamla, sonraki tekrar gelmemeli. Yeniden açınca zamanlayıcı başlamalı.
- 35%, 65%, 100% karakter boyutlarında balon ve hareket. Moon Shade'i uzun süre açık tut.
- Paketlenmiş standalone EXE'yi Python/Pygame kurulu olmayan Windows x64 cihazda dene.

## Doğrulama
252/252 otomatik test Xvfb/Linux ortamında başarılı. Bunun 11'i P0 regresyon testidir; gerçek Tk child süreciyle balon gösterimi, boyut değişikliği, iptal ve mod geçişi çalıştırılmıştır. Windows'a özgü odak davranışı gerçek Windows'ta doğrulanmış değildir. Go başlatıcı PE32+ x64 GUI olarak derlendi. 77 görsel/ses/ikon dosyası 2.28.8 ZIP'i ile SHA-256 bazında birebir aynı. Ana arayüz, Bazaar ve diğer tasarım planları bu hotfix'in kapsamı dışındadır.
