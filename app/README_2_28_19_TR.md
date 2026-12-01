# Virtual Khonshu 2.28.19 — Lunar Planner (test)

- Duties: Set date düğmesine bas, aylık takvimden gün seç ve yerel saati HH:MM olarak ayarla. Ay değiştirme, Today, saat/dakika düğmeleri, Save, Cancel ve Clear date mevcut. Geçmiş günler seçilemez. Planlanan saatten önce bildirim gelmez. Tekrar aralığı 0 ise tek seferlik hatırlatma; diğer değerler planlanan saatten sonra tekrar eder. Clear date planı kaldırır.
- Lunar Calendar: Üstteki takvim ikonundan veya Duties > Lunar calendar düğmesinden aç. Aylar arasında geçiş yap, Today ile bugüne dön, bir gün seç ve + Plan duty ile görev başlığı ve saatini gir. Yeşil noktalar tamamlanmamış planlı görevleri işaretler. Tamamlananlar seçili günün listesinde gösterilir. Seçili günün ilk üç görevi görünür, diğerlerine Duties listesinden ulaşılabilir.
- Ay evreleri ortalama 29.530588853 günlük sinodik döngüden çevrimdışı tahmin edilir; astronomik efemeris veya tam evre geçiş saati değildir.
- Hatırlatmalar uygulama açıkken (Moon Shade dahil) çalışır; kapalıyken işletim sistemi arka plan servisi yoktur. Kaçırılan bildirim sonraki açılışta tek sefer tetiklenir.
- Focus ve ödüller Lunar Cycle sürümündeki gibi korundu. Resting ve diğer art dosyaları değişmedi.
- Eski kayıtlar mevcut taşıma sistemi üzerinden korunur. Kişisel canlı kayıt paketlenmez.
- BUILD_STANDALONE.bat ile Windows x64 bağımsız dağıtım derlenebilir. Bu kaynak paketteki önceki EXE yalnızca eski başlatıcıdır, yeni bağımsız EXE henüz Windows'ta derlenmedi.
- Testler: 67 hedefli test başarılı; tüm 320 testte 309 başarılı, 1 atlandı, 7 başarısız, 3 hata. Aynı 10 başarısız/hatalı test v2.28.18 temel paketinde de görüldü (görüntü sunucusu ve eski Tk testleri). Yeni Pygame ekranı gerçek Windows'ta ayrıca denenmeli.

## Lunar Cycle (test)
- Full Moon (yaklasik evre penceresi): tamamlanan Focus araliginda normal +1 Discipline yerine +2. Ay evresi tamamlanma gunune gore belirlenir; giris odulu, streak veya kayip yok. Ayrı XP/level sistemi yoktur.
- New Moon: Khonshu kendi bos zamaninda daha seyrek hareket eder ve dusunceli olur. Kullaniciya ceza yok; Focus ve Pray olasiliklari degismez.
- Takvim secili tarihin evre etkisini gosterir.
- Windows derleme testi artik takvim ekranini da acar.

## Calendar picker revizyonu
- Tarih yazma kaldırıldı; görsel ay takvimi kullanılır. Saat alanı klavye veya düğmelerle düzenlenir.
- Windows startup-check takvim ve yeni tarih seçiciyi açar. Bu paket kaynak + derleme aracıdır, bağımsız EXE henüz derlenmedi.
