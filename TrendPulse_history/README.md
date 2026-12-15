# TrendPulse — Wikipedia ham veri başlangıcı

Bu paket, 30 konu için İngilizce Wikipedia'nın günlük sayfa görüntülenmelerini toplar.
Hedef dönem: **22 Kasım 2024–21 Kasım 2026 (730 tam UTC günü)**.
Katalog: 10 teknoloji şirketi, 10 oyun, 10 film.

## Veriyi kullanma

İndirilen paketin `data/raw/wikimedia_history/` klasöründeki dosyalar ham API yanıtlarıdır.
Veri zaten paket içindeyse ilk analiz için toplama komutunu tekrar çalıştırman gerekmez.
Her konunun verisi kendi klasöründeki `pageviews.json` içindedir.

| Dosya | İçerik |
|---|---|
| `topics_wikipedia_30.json` | Konu kimliği, görünen ad, kategori ve sorgulanan Wikipedia başlığı |
| `run.json` | Tarih aralığı, kaynak, boyutlar ve bu çalıştırmanın sabit konu listesi |
| `collection_summary.json` | Alınan/eksik yanıtlar, kayıt sayıları ve kalite işaretleri |
| `<topic>/pageviews.json` | Başarılı API yanıtının değişmeden saklanan gövdesi |
| `<topic>/pageviews.meta.json` | İstek, kaynak, çekilme zamanı, SHA-256 ve ayrı kalite kontrolleri |
| `<topic>/pageviews.attemptN.body` | Numaralı denemenin yanıtı; nihai dosyanın kopyası olabilir |
| `<topic>/pageviews.attemptN.meta.json` | İlgili denemenin durumu ve hatası |

**Analiz için yalnızca nihai `pageviews.json` dosyalarını oku.** Deneme gövdelerini veya
metadata dosyalarını veri satırı gibi birleştirme. Eski üç konuluk pilotun örtüşen
tarihlerinin ayrıca eklenmesi aynı gözlemleri iki kez saydırabilir. Dosyaları silmeden,
hangi snapshot'ı kullandığını kendi analizinde açıkça seç.

Ham JSON'da kayıtlar `items` dizisindedir. Alanlar:

- `timestamp`: UTC günü, `YYYYMMDD00` biçiminde.
- `views`: API'nin döndürdüğü günlük sayfa görüntülenmesi.
- `article`, `project`: Sayfa ve proje.
- `granularity`: `daily`.
- `access`: `all-access`.
- `agent`: `user`; bu ölçüm tekil kişi sayısı değildir.

Bu pakette veri temizleme, tarih dönüştürme, birleştirme, SQL, özellik üretimi, analiz,
model veya notebook çözümü bulunmaz. Bunlar senin çalışma alanın. Kalite kontrolleri
yalnızca sorunları ayrı metadata içinde bildirir; ham yanıtı düzeltmez ve eksikleri doldurmaz.

## İlk çalışma hedefin

Önce tek bir konu olan `nvidia/pageviews.json` dosyasını kendi notebook'unda aç.
`items` yapısını tanı, satır ve sütunları incele; tarih ve veri tipi kararlarını kendin ver.
Sonra aynı okuma yaklaşımını diğer konulara uygula. Konu kimliğini kaybetme.
Kategori bilgisini konu kataloğunda bulabilirsin. Henüz model kurman gerekmiyor.

## Toplama veya eksik isteği tamamlama

Python 3.11+ ve uv kullanılır. Bu klasörde PowerShell aç:

```powershell
uv sync
uv run python collect_wikipedia.py --contact "KENDI_EPOSTAN" --days 730 --end 2026-11-21
```

Aynı komut, aynı konu listesi ve tarih aralığı için kaydedilmiş dosyaları atlar.
`--resume` gerekmez. Başka bir tarih aralığı veya konu listesi ayrı bir veri klasörü oluşturur.
Varsayılan bitiş günü yeniden üretilebilirlik için 2026-11-21'de sabittir.
Farklı gün kullanmak istediğinde `--end` değerini açıkça değiştir.

İstekler sırayla ve yanıtlar arasında varsayılan 2 saniye beklenerek gönderilir.
429 yanıtında bekleme diske kaydedilir ve işlem durur. Aynı komutla devam edildiğinde
kayıtlı bekleme tamamlanmadan yeni istek yapılmaz. Aynı klasörde eşzamanlı ikinci
toplayıcı işletim sistemi kilidiyle engellenir. `Ctrl+C` sonrası aynı komutla devam edilebilir.

Programın `DONE` demesi tek başına eksiksiz veri demek değildir. Satır sayılarını,
`flagged_topics`, `failed_topics` ve `unvisited_topics` alanlarını kontrol et.
SHA-256 kontrolü kaydedilmiş bir ham dosyanın değiştiğini görürse onu ezmeden durur.

Bu paket GDELT'ye istek göndermez. Önceki GDELT verileri bu pakete dahil edilmemiştir.

## Kapsam ve sınırlar

- Konular Kasım 2026'da amaçlı olarak seçilmiş bir pilot kataloğudur; rastgele veya
  geçmişte dondurulmuş bir örneklem değildir. Sonuçları bütün internet trendlerine genelleme.
- Tek bir İngilizce Wikipedia başlığı izlenir. Yönlendirme başlıkları, diğer diller ve
  geçmişte kullanılan sayfa adları otomatik birleştirilmez. Sayfa taşınmaları ayrıca incelenebilir.
- Eksiksiz tarih dizisi, tüm ölçüm ve kapsam sorunlarının giderildiği anlamına gelmez.
- 30 × 730 gözlem birbirinden bağımsız 21.900 örnek değildir. Zaman sırası ve konu ilişkileri
  model değerlendirmesinde dikkate alınmalıdır.
- Wikipedia ilgisi; satış, gelir veya toplam pazar talebi ölçümü değildir.

## Kaynaklar

- Wikimedia Analytics API: https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/reference/page-views.html
- Kullanım, istemci tanımlama ve hız politikası: https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html
- API verisinin lisansı: CC0 1.0 (Wikimedia erişim politikası).
- Konu başına kullanılan gerçek URL ve çekilme zamanı metadata içinde saklanır.
