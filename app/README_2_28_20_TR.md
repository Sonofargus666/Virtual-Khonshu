# Virtual Khonshu 2.28.20 — Divine Respite (test)

## ART LOCK — Rev.04
- Coffee Spawn ve Scarab Companion, 26 Kasım'da onaylanan GIF dosyalarının birebir kopyalarıdır. Yeniden çizim, yeniden kodlama, renk/palet/alpha değişikliği yapılmadı.
- Kısa ve uzun molalarda eski Resting ve Lean Back yerine Coffee Spawn → Scarab Companion sırayla oynar. Önce tüm altı kare orijinal hızıyla ileri yönde oynar (Coffee 1,50 s; Scarab 2,88 s), ardından son kare 8 s tutulur. Bu ek bekleme yalnızca oynatma kodundadır; GIF'e dokunulmadı. Mola sona erdiğinde Writing veya Finish devreye girer. Pause/Resume aynı animasyon karesini korur; Skip break çalışır.
- Focus paneli, ana görünüm ve Moon Shade aynı LunarFocus durumunu kullanır. Var olan en-boy oranını koruyan nearest-neighbor ölçekleme aynen kullanılır. Onaylı yeni çizimlerin masa yönü ve oranları Writing'den farklı olduğu için geçişte görünüm değişebilir; bu farkı gidermek için art üzerinde değişiklik yapılmadı.
- Writing, Desk Scan, Thinking, Sealing, Unrolling, Frustration (%25 seçim ağırlığı), Divine Dismissal, Lunar Calendar, ödüller, mevcut kozmetikler ve kayıt taşıma sistemi korunur. Önceki Resting/Lean Back GIF'leri silinmedi. Divine Acquisition bu paketin kapsamına alınmadı.

## Windows'ta deneme
1. Önceki sürümü normal şekilde kapat. Eski kayıtları yedekle. ZIP'i eski sürümle aynı üst klasöre, ayrı `Virtual_Khonshu_2_28_20` klasörü olarak çıkar.
2. Mevcut Python ortamında `KHONSHU_2_BASLAT.bat` ile kaynak sürümü aç. Gerekiyorsa `py -m pip install -r requirements.txt`.
3. Lunar Focus: Focus=1 min, Short break=1 min, Long break=1 min, Cycles=2. Başlat, mola sırasında iki animasyonu, Pause/Resume, Skip break ve Moon Shade görünümünü kontrol et.
4. Bağımsız Windows x64 EXE için `BUILD_STANDALONE.bat` ile Windows üzerinde derle. Kaynak paketinde mevcut eski launcher tutulmuştur; yeni standalone EXE değildir. Gerçek Windows/SDL ekran ve Moon Shade davranışı henüz doğrulanmamıştır.

## Testler
333 test: 322 başarılı, 1 atlandı, 7 başarısız, 3 hata. Aynı 10 başarısız/hatalı test, değiştirilmemiş 2.28.19 paketinde de mevcut (Tk/display ortamı ve eski Duties testi). 2.28.19'daki ayrıca başarısız olan simüle açılış testi düzeltildi. Yeni altı Rest testi başarılı. Pygame kurulu olmadığı ve bu ortamda paket edinilemediği için gerçek Windows/SDL testi yapılamadı. Windows derleme scripti yeni Rest testlerini ve iki animasyonu içeren açılış kontrolünü çalıştırır.
