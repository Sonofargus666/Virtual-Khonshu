# Virtual Khonshu 2.28.12 — Living Rituals

- Kullanıcı tarafından onaylanan Oracle (hayat ağacından yaprak alma/okuma) ve Blessing (kollarını açıp altın kutsama) GIF'leri `animations/` içinde orijinal baytlarıyla saklanır. Oynatma tek seferlik, zaman tabanlıdır; sonrasında mevcut kuşanılmış kozmetikler geri gelir. Oracle son karede kısa süre bekler. Şimdilik ritüel GIF'lerinde varsayılan kıyafet vardır.
- Oracle, günlük sözü değiştirmeden aynı gün yeniden açılabilir ve ritüeli yeniden oynatabilir. `Replay ritual` düğmesi de bu işlevi çağırır. Aynı ritüel oynarken art arda tıklamak animasyon/sesi baştan başlatmaz. Bekleyen sohbet yanıtı iptal edilir, eski panel önbelleği temizlenir. Günde tek yeni söz kuralı korunur.
- İki ayrı özgün WAV ses efekti: Oracle için yaprak hışırtısı ve hafif çan tonları, Blessing için sıcak yükselen çınlama. F3 → Audio içinde Oracle / Blessing sound ve Ritual volume (varsayılan %40), iki ayrı önizleme düğmesi. Ses ve animasyon ayarları bağımsızdır.
- Windows sistem bildirimleri, ana ekran yerleşimi, Moon Shade, mevcut kozmetikler, görev yakma GIF'i ve kayıt uyumluluğu korunur. Judge animasyonu eklenmedi.
- 268 unittest, Linux/Xvfb altında başarılı. Gerçek Pygame ekranı ve Windows ses/animasyon davranışı burada doğrulanmadı (Pygame kurulu değil). Kullanıcının tarif ettiği Oracle hatasının kesin sebebi, Windows'ta yeniden üretilmeden teyit edilemez. EXE mevcut başlatıcıdır; bağımsız Windows dağıtımı henüz derlenmedi.

ZIP'i ayrı klasöre çıkarın; önceki örneği kapatıp `Virtual Khonshu.exe` ile açın. Python/Pygame bağımlılıkları için önceki gereksinimler geçerlidir. Oracle'ı F5 ile açıp tekrar açarak ve Replay ritual ile aynı sözün kaldığını kontrol edin. Blessing'i ayrı deneyin. F3 → Audio'dan sesleri ayarlayın.
