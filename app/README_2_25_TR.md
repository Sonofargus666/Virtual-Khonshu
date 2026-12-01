# Virtual Khonshu 2.25 — The Mortal Interface

Bu sürüm, 2.24'teki onaylı bütün Khonshu, Moon Shade, tapınak ve başlık PNG dosyalarını **değiştirmez**. Yapılan değişiklikler yalnızca kod ve yeni yerel kullanıcı pencereleridir.

## Kurulum

1. ZIP'i ayıkla. Eski `Virtual_Khonshu_2_24` klasörünü ilk açılışa kadar **aynı üst klasörde tut**; böylece eski kayıtlar otomatik bulunabilir.
2. `KHONSHU_2_BASLAT.bat` dosyasını aç. Python 3, Ollama (`qwen2.5:3b`) ve `requirements.txt` içindeki paketler gerekli.
3. İlk açılıştan sonra kendi `khonshu_state.json` dosyası yeni klasöre yazılır. Onu ileride yedekleyebilirsin. Eski sürümün dosyası değiştirilmez.

## Klavye kısayolları ve yeni özellikler

- **F1 — Chat History:** Yeni sohbetler ve (varsa) önceki sürümün son sohbeti, AI'nın 12 tur sınırından bağımsız olarak okunabilir/kopyalanabilir. 600 mesaja kadar **yerel** arşiv. `Delete Archive` ile silinir. Önceki sürümden geriye dönük bütün eski sohbetleri kurtaramaz; yalnızca önceki sürümde gerçekten kaydedilmiş olan son `chat_history` alınabilir.
- **F2 — Saved Facts:** 8 kalıcı hafıza notunu görüntüle, ekle, düzenle, sil. Şifre/kimlik doğrulama anahtarı gibi hassas bilgiler kaydedilmez.
- **F3 — Settings:** Moon Shade boyutu **%35–100**, saydamlığı **%10–100**; ayrıca **Plain English** (varsayılan) veya **Mythic English**. Ayarlar aynı anda yüzen pet'e uygulanır.
- **Chat input:** Sol/Sağ ok, Home/End, Delete, Backspace, Ctrl+A, Ctrl+C/V/X. İmleç neredeyse yazı oraya eklenir. Ctrl+C/X bütün metin seçildiğinde çalışır.
- **J:** Judge kısayolu mevcut; yardım satırında artık görünür.
- **Reset Progress:** F3 > Reset Progress... Devotion ve diğer sayaçları sıfırlar; sohbet arşivi/notları/ayarları korur.

## Kayıt politikası (2.25 ile değişti)

- Yeni sürüme geçerken **ilerleme sayaçları, kayıtlı notlar, kullanıcı ayarları ve yeni sohbet arşivi korunur.** Sürüm değişiminde otomatik sıfırlama kaldırıldı.
- **AI sohbet belleği** yine yalnızca o uygulama oturumunun 12 turunu ve geçici özetlerini içerir; kapanıp açınca yeni bir oturum olur.
- **Sohbet arşivi** (F1) ise ayrı tutulur ve otomatik kaydedilir. Arşiv içeriği *şifrelenmemiş JSON olarak* uygulama klasörüne yazılır; başkalarına ZIP yollarken `khonshu_state.json` dosyanı ekleme.
- Moon Shade saydamlığı bütün küçük pencereye uygulanır: çok düşük yüzde konuşma balonlarını da soluk gösterebilir.
- Türkçe sohbet, görevler, doğal dille alarm ve Daily Oracle **bu sürüme dahil değil**. Bunlar sırasıyla sonraki sürümlerde ele alınacak.

## Sınırlar / test

`python -m unittest discover -p "test_*.py"` komutuyla otomatik Python testleri çalıştırılabilir. Windows Pygame/Tk/Ollama gerçek çalıştırması bu ortamda mümkün olmadığı için özellikle F1/F2/F3 pencereleri, Moon Shade opacity/scale ve Ollama'nın gerçek dil seviyesi kullanıcı bilgisayarında doğrulanmalı.
