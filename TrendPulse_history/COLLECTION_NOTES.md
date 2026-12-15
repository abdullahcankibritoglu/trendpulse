# Toplama sonucu — 22 Kasım 2026

- Kaynak: Wikimedia Pageviews API, İngilizce Wikipedia, all-access, user, daily.
- Dönem: 22 Kasım 2024–21 Kasım 2026, 730 gün.
- 30 konu: 10 teknoloji şirketi, 10 oyun, 10 film.
- 30/30 başarılı HTTP yanıtı, her konuda 730 satır, toplam 21.900 konu-gün kaydı.
- Tarih ve yapı kontrollerinde eksik gün, yinelenen gün, aralık dışı gün, bozuk satır veya geçersiz görüntülenme değeri bulunmadı.
- Her nihai yanıtın SHA-256 değeri kendi metadata kaydıyla eşleşiyor; ham gövde deneme dosyasıyla birebir aynı.
- NVIDIA, Minecraft ve Interstellar'ın önceki pilotla örtüşen 90 günlük kayıtları tamamen aynı. Bunları tekrar ekleme.
- Toplayıcı 8 otomatik senaryo testinden geçti: ham baytların korunması ve devam etme, eksik gün işaretleme, kalıcı 429 beklemesi, geçici sunucu hatası, bozuk JSON, tarih/alan sorunları, değiştirilmiş ham dosyanın korunması ve eşzamanlı çalıştırma kilidi.
- Canlı toplama bu çalışma ortamında curl tabanlı HTTP taşımasıyla, aynı toplama ve kalite kontrol fonksiyonları kullanılarak yapıldı. Paketteki normal komut httpx kullanır. Windows kilit dalı bu Linux ortamında canlı test edilmedi.
- Bu bulgular yapısal kontrollerdir; sayfa adı değişimleri, örneklem seçimi, ölçüm yanlılıkları ve model uygunluğuna ilişkin kararların yerine geçmez.
- Veri temizlenmedi, birleştirilmedi, eksikler doldurulmadı; SQL, özellik üretimi veya modelleme yapılmadı.

İlk adım: README.md içindeki veri düzenini incele; kendi notebook'unda nvidia/pageviews.json ile başla.
