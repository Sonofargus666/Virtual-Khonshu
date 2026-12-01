# Virtual Khonshu 2.28.25 — Homecoming Moon

- AFK başladığında Moon Shade pencere konumu kaydedilir. Kullanıcı fare/klavye ile geri döndüğünde tek adımda o konuma ışınlanır. Ekran kullanılabilir alanı daralmışsa konum sınırlandırılır.
- Devriye bitiminde önceki yön ve hareketsiz bekleme korunur. Eski AFK balonu kaldırılır; dönüş repliği normal 300 ms fade ile gösterilir (hatırlatıcılar önceliklidir, AFK Comments kapalıysa replik yoktur).
- Yeni devriye yeni başlangıç konumunu alır. Başka bir nedenle (örneğin Focus başlatılması) iptal edilen devriye eski bir konumu daha sonra kullanmaz.
- Görseller, Focus animasyonları, 21 AFK repliği ve ayarlar korunmuştur.

Kaynak test paketi: ZIP'i ayrı bir klasöre çıkarın ve KHONSHU_2_BASLAT.bat ile başlatın. Paketteki önceki tip EXE başlatıcı bağımsız Windows derlemesi değildir. Bu sürümün standalone EXE'si henüz derlenmedi. Windows üzerinde canlı test gereklidir.
