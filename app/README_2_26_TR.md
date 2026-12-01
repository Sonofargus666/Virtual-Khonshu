# Virtual Khonshu 2.26 — Moon Duties & Daily Oracle

Bu sürüm 2.25.1'in üzerine kuruludur. Khonshu'nun ve Mısır tapınağının **onaylı PNG görselleri birebir korunmuştur**. Her yeni sürümde ilerleme sayacı, sohbet arşivi, notlar, Moon Shade ayarları ve bu sürümden itibaren hatırlatıcılar korunur (eski klasörü yeni klasörle aynı üst klasörde tutun).

## Yeni özellikler

### F4 — Moon Duties / yerel hatırlatıcılar

- Ana pencerede alttaki **DUTIES F4** düğmesine basın veya **F4** kullanın.
- Doğal dil kutusuna İngilizce ya da Türkçe bir hatırlatıcı yazın. Aynı komutlar ana sohbet kutusuna da yazılabilir.
- Hatırlatıcıları **görüntüleyebilir, ekleyebilir, düzenleyebilir, duraklatabilir, yeniden etkinleştirebilir veya silebilirsiniz**.
- Program çalışırken zamanlanan görevler Moon Shade'deyken **karaktere bağlı konuşma balonu**, ana pencere görünürken **masaüstü bildirimi** olarak gelir. Önceki bildirim akışının aynısı kullanılır.
- Tek seferlik, günlük ve haftalık tekrarlar desteklenir. Aynı anda en çok 128 hatırlatıcı saklanır.
- Bilgisayar uyku modundaysa veya uygulama kapalıysa **tam saatinde alarm garanti edilemez**. Program yeniden açıldığında gecikmiş tek seferlik hatırlatıcı bir kere bildirilir; tekrarlanan görevlerde kaçırılan her gün için ayrı ayrı bildirim yağdırılmaz.
- Bu uygulama Windows'tan ek yönetici izni istemez, program açmaz, kabuk komutu çalıştırmaz ve sistemin alarm uygulamasını kontrol etmez. Hatırlatıcılar yalnızca bu uygulamanın yerel JSON kayıt dosyasındadır.

**Örnekler**

```text
Remind me in 30 minutes to drink water
Set an alarm in 30 minutes
yarın saat 19:00 ödevimi hatırlat
bana 5 gün sonra proje teslimini hatırlat
her gün saat 19:00 proje için bana hatırlat
remind me every day at 7 PM until Friday about my project
remind me every Monday at 09:00 to study
show my reminders
```

Tarih/saat bulunmayan belirsiz hatırlatıcı komutlarında Khonshu bilgi ister; keyfi bir saat belirlemez. Saatler bilgisayarınızın **yerel saatine** göredir. Değiştirmek için F4 > Edit menüsünde `YYYY-MM-DD HH:MM` biçimini kullanın.

### F5 — Daily Oracle / Fortune Cookie

- Ana ekranda alttaki **ORACLE F5** düğmesi veya **F5**.
- Her takvim gününde bir özgün ay sözü seçilir. Gün içinde yeniden baktığınızda aynı söz görünür, ertesi gün güncellenir.
- **F3 > Daily Oracle language** ile söz dilini **English / Türkçe** yapabilirsiniz.
- Bu çevrimdışı, yerel söz koleksiyonudur; Qwen'e çağrı yapmaz.

### F3 — Dinamik Moon Shade

- **Gentle float** (eski hareket), **Dynamic — pauses & drifting** (arada durur, yavaşça süzülür ve yana kayar) veya **Still** (hareketsiz).
- Görseller yeniden çizilmez; mor kenar düzeltmesi ve orijinal sprite'tan nearest-neighbor küçültme korunur.

### F2 — Kayıtlı notlar

- Kalıcı hafıza notlarının üst sınırı **8'den 16'ya** çıktı; görüntüleme/düzenleme/silme korunuyor.

## Önceki sürümden devam eden özellikler

- F1: Yerel kaydırılabilir sohbet arşivi; AI'ın 12 turluk kısa hafızasından ayrıdır.
- F2: Kaydedilmiş bilgi yönetimi.
- F3: Boyut (%35–100), opaklık (%10–100), sade/teatral İngilizce, Moon Shade hareketi ve Oracle dili.
- Sol/sağ ok, Home/End/Delete/Backspace metin imleci.
- J: Judge.

## Henüz bu sürümde olmayanlar

- **Tam Türkçe sohbet ve Türkçe ana arayüz**: Türkçe hatırlatıcı komutları ve günün sözü çalışır; Qwen konuşma modu/menüler şimdilik İngilizcedir. İleriki bir sürümde bütün arayüz ve model yanıtları birlikte yerelleştirilmeli.
- **Uygulama tamamen kapalıyken Windows seviyesinde bağımsız alarm**: Bunun için ayrıca izinli Windows Zamanlanmış Görev entegrasyonu ve gerçek cihaz testi gerekir.
- Daha gelişmiş çok kareli karakter animasyonları; 2.26, onaylı sprite'ı bozmadan hareket çeşitliliğini artırır.

## Kurulum

1. **`Virtual_Khonshu_2_25_1`** klasörünüzü silmeyin. Yeni ZIP'i **aynı üst klasöre** ayıklayın (`Virtual_Khonshu_2_26`).
2. `KHONSHU_2_BASLAT.bat` dosyasını açın. Python 3, Pygame, Pillow ve Ollama `qwen2.5:3b` daha önceki gibi gereklidir. Eksikse `py -m pip install -r requirements.txt`.
3. **F4** panelinden bir test hatırlatıcısı ekleyin. Örneğin `Remind me in 2 minutes to test notifications`.
4. Moon Shade'e geçip balonun gelip gelmediğini, sonra **F5** ile Oracle'ı test edin.

**Test durumu:** Kaynak kod / mantık / veri taşıma / görsel SHA-256 karşılaştırması otomatik test edildi. Windows üzerinde çalışan gerçek GUI ve gerçek bildirimler bu ortamda doğrulanamadı.

**Gizlilik:** Kendi kişisel `khonshu_state.json` dosyanızı arkadaşlarınıza göndermeyin. Uygulama kişisel verilerini yerel JSON içinde açık metin olarak tutar.
