# Virtual Khonshu 2.25.1 — Moon Shade Fringe Fix

2.25 kullanıcı arayüzü ve tüm onaylı Khonshu/tapınak görselleri korunarak hazırlanmış bakım güncellemesi.

## Yenilikler

- **Mor çizgi / şeffaflık düzeltmesi:** Moon Shade, her zaman `khonshu_locked_pet.png` dosyasının orijinal halinden yeniden boyutlandırılır. LANCZOS (yarı saydam ara kenar renkleri oluşturan filtre) yerine piksel-art için keskin **nearest-neighbor** kullanılır. Şeffaflık maskesi görüntülenen kopyada 0/255 olarak tutulur. **PNG dosyasına dokunulmadı.**
- **Saydamlık ve ölçek:** F3'teki %35–100 boyut ve %10–100 pencere saydamlığı ayarları korunur. Kaydırıcı değişiklikleri kısa aralıklarla toplu uygulanır, sürekli disk yazılmaz. Pencerenin saydamlığı **konuşma balonuna da uygulanır**.
- **Moon Shade hareketi:** F3 > Moon Shade movement > **Still · no bobbing** hareketi kapatır. **Gentle float** varsayılan, eski süzülme animasyonudur. Bu küçük konfor seçeneğidir; farklı animasyonlar ileri sürümlerde ele alınacaktır.
- **Saved Facts düzeltmesi:** F2 not düzenleme penceresinde boş değer yanlışlıkla not silmeye yol açmaz. Silmek için Delete düğmesi kullanılır.
- **Eski veriler korunur:** 2.25 progress, sohbet arşivi, kayıtlı notlar, Moon Shade boyut/saydamlık ve İngilizce üslup ayarları yeni sürüme aktarılır.

## Kurulum

1. ZIP'i aç. **`Virtual_Khonshu_2_25`** klasörünü yeni **`Virtual_Khonshu_2_25_1`** klasörüyle **aynı klasörde** tut. Böylece 2.25'teki kendi `khonshu_state.json` dosyan otomatik bulunabilir.
2. Yeni klasördeki **`KHONSHU_2_BASLAT.bat`** dosyasını aç. Python 3, Pygame, Pillow ve Ollama (`qwen2.5:3b`) önceki gibi gerekli. Eksikse `py -m pip install -r requirements.txt`.
3. F3 > Character size kısmını sırasıyla **%100 → %65 → %35 → %80** yap. Mor çizgiler ve kesilmiş pelerin görünüyor mu kontrol et. Opacity'yi %100 → %50 → %10 → %100 dene.
4. İstersen F3 > Moon Shade movement > **Still** seç. Moon Shade'e dönüp yeniden açılana kadar hareketi durdurduğunu gözlemle.
5. F1 ve F2'de sohbet geçmişi ve kayıtlı notlarının yerinde olduğunu doğrula. F2'de boş not düzenlemesinin eski notu silmediğini kontrol et.

**Not:** Bu ortamda gerçek Windows/Tk pencere render testi yapılamadı. Dolayısıyla mor çizgi sorunu kullanılan ölçekleme mantığında düzeltilmiş olsa da farklı Windows görüntüleme ayarlarında görünümü cihazında doğrulamalısın.

Türkçe arayüz, doğal dil alarm/hatırlatıcılar ve tam animasyon çeşitleri bu bakım sürümüne dahil değildir; ileriki sürümlere ayrılmıştır. Sohbet arşivi kullanıcının kendi cihazında şifrelenmemiş JSON olarak tutulur. Arkadaşlarına gönderirken kendi `khonshu_state.json` dosyanı paketleme.
