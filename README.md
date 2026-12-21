# Türkiye Elektrik Görünümü | 2015–2025 ve 2026

**Neslihan Uzan** · Bağımsız Veri Analizi · 21 Aralık 2026

Türkiye elektrik talebi, üretim karması, sektörlere göre net tüketim, kurulu güç ve elektrik sektörü emisyonlarının Python ile analiz edildiği çalışma. 2026 karşılaştırması yalnızca **Ocak–Ekim** dönemini kapsar.

## Proje yapısı

| Dosya / klasör | İçerik |
|---|---|
| `analysis.py` | Veri okuma, temizleme, karşılaştırma ve hesaplamalar |
| `visualizations.py` | Rapordaki grafiklerin Matplotlib kodları |
| `analysis.ipynb` | Analiz adımları ve hesaplanmış örnek tablolar |
| `data/` | Sektör payları, veri kaynağı notları ve girdi sürümü özeti |
| `outputs/` | 20 CSV ve 13 PNG (çalıştırma çıktıları) |
| `tests/` | Rapor değerleri ve hesaplama tutarlılığı için kontrol testleri |

## Kurulum ve çalıştırma

Python 3.11+ önerilir. Paket sürümleri `requirements.txt` dosyasında belirtilmiştir.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analysis.py "/ham/verilerin/klasoru" outputs
python -m unittest discover -s tests -v
```

Ham veri klasörünün içinde şunlar bulunmalıdır:

- Ember `release_generation_yearly_global.csv`
- Ember `release_generation_monthly_global.csv`
- TÜİK Cinsiyete Göre Nüfus Excel dosyası (adı `Cins` ile başlayan .xlsx)
- TEİAŞ 2019–2025 yıllarına ait 7 elektrik üretim-tüketim Excel raporu (her yıl için adı ilgili yıl ile başlayan tek .xlsx)

Ham dosyalar bu depoya eklenmemiştir. Sektör tablosu `data/` içinde ayrıca yer alır. [Veri ve sürüm bilgileri](data/README.md) sayfasına bakılabilir. Aynı arşiv verileriyle çalıştırıldığında rapordaki değerler yeniden elde edilir; farklı dosya sürümlerinde kod uyarı verir.

Notebook ile ilerlemek için proje klasöründe aşağıdaki komutları çalıştırın. Ham veri klasörünü `ENERGY_RAW_DATA` ortam değişkeniyle belirtin; bu değişken tanımlı değilse `data/raw` kullanılır.

```bash
python -m pip install jupyterlab
export ENERGY_RAW_DATA="/ham/verilerin/klasoru"
jupyter lab analysis.ipynb
```

Önceden oluşturulmuş çıktılar, ham dosyalar olmadan da `outputs/` üzerinden incelenebilir.

## Analiz ve çıktı eşleştirmesi

| Rapordaki görsel | Grafik | Hesaplama tablosu |
|---|---|---|
| Kapak göstergeleri | [summary.png](outputs/summary.png) | [summary_metrics.csv](outputs/summary_metrics.csv) |
| Şekil 1 — Türkiye ve dünya talebi | [demand_absolute.png](outputs/demand_absolute.png) | [annual.csv](outputs/annual.csv) |
| Şekil 2 — Talep endeksi | [demand.png](outputs/demand.png) | [annual.csv](outputs/annual.csv) |
| Şekil 3 — Nüfus ve kişi başına talep | [population_comparison.png](outputs/population_comparison.png) | [population_comparison.csv](outputs/population_comparison.csv) |
| Şekil 4 — Sektör tüketimi | [sector_consumption.png](outputs/sector_consumption.png) | [sector_consumption.csv](outputs/sector_consumption.csv), [sector_change.csv](outputs/sector_change.csv) |
| Şekil 5 — Üretim karması | [generation.png](outputs/generation.png) | [generation_mix.csv](outputs/generation_mix.csv), [generation_shares.csv](outputs/generation_shares.csv) |
| Şekil 6 — Kaynakların üretim değişimi | [generation_changes.png](outputs/generation_changes.png) | [generation_changes.csv](outputs/generation_changes.csv) |
| Şekil 7 — Kurulu güç | [capacity.png](outputs/capacity.png) | [capacity.csv](outputs/capacity.csv) |
| Şekil 8 — Emisyonlar ve yoğunluk | [emissions.png](outputs/emissions.png) | [emissions.csv](outputs/emissions.csv) |
| Şekil 9 — Aylık talep | [monthly_demand.png](outputs/monthly_demand.png) | [monthly_demand.csv](outputs/monthly_demand.csv), [monthly_demand_yoy.csv](outputs/monthly_demand_yoy.csv) |
| Şekil 10 — Aylık üretim karşılaştırması | [monthly_sources.png](outputs/monthly_sources.png) | [monthly_comparison.csv](outputs/monthly_comparison.csv), [monthly_generation_shares.csv](outputs/monthly_generation_shares.csv) |
| Şekil 11 — Hidroelektrik ve doğal gaz | [hydro_gas.png](outputs/hydro_gas.png) | [hydro_gas.csv](outputs/hydro_gas.csv), [Tablo 1](outputs/hydro_gas_selected.csv) |
| Şekil 12 — TEİAŞ–Ember talep farkı | [teias_gap.png](outputs/teias_gap.png) | [Tablo 2](outputs/teias_comparison.csv), [üretim karşılaştırması](outputs/teias_generation_comparison.csv) |

![Türkiye ve dünya elektrik talebi endeksi](outputs/demand.png)

![Türkiye elektrik üretim karması](outputs/generation.png)

## Yöntem ve veri kapsamı

- Talep serisi Ember `Demand` kaydından; üretim, `Total generation` kaydından alınır. Alt kaynaklar ile toplulaştırılmış kaynaklar aynı toplama dahil edilmez.
- Kişi başına talep = TWh × 10⁹ / yıl sonu nüfusu. Endeks = ilgili yıl / 2015 × 100. Yüzde değişimler yuvarlanmamış değerlerle hesaplanır.
- Sektör miktarları = net tüketim × yayımlanmış sektör payı / 100. Paylar yuvarlanmış olduğundan sonuçlar yaklaşık değerlerdir. Net tüketim, toplam talep ile aynı gösterge değildir.
- Kurulu güç (GW) ile elektrik üretimi (TWh) ayrı göstergelerdir. Emisyon değerleri Ember'ın elektrik sektörüne ilişkin tahminleridir; ulusal sera gazı envanteri değildir.
- Aylık karşılaştırmada her iki yılın Ocak–Ekim ayları kullanılır. Eksik ay kontrolü yapılır; 2026 tam yıl tahmini yapılmaz.
- TEİAŞ `Kaynaklara Göre` sayfasındaki O sütununun toplamları GWh'den TWh'ye dönüştürülür. Ayrıştırılamayan güneş üretimi boş (NA) bırakılır. Kaynaklar arasındaki farkın kesin nedeni doğrulanmamıştır.
- Yıllık ve aylık Ember arşivleri farklı sürümler olabilir. Yerel arşiv tarihleri sırasıyla 30.10.2026 ve 18.12.2026'dır; bunlar resmi yayın tarihleri değildir. [Girdi özetleri](outputs/input_versions.csv) tam sürümü kontrol etmeye yardımcı olur.
- Nedensel etki testi ve gelecek tahmini bu çalışmanın kapsamında değildir.

## Veri kaynakları

- [Ember — Yearly Electricity Data](https://ember-energy.org/data/yearly-electricity-data/)
- [Ember — Monthly Electricity Data](https://ember-energy.org/data/monthly-electricity-data/)
- [TÜİK — Nüfus verileri](https://data.tuik.gov.tr/)
- [TÜİK/TEDAŞ — İstatistiklerle Türkiye 2025, Tablo 14.3](data/README.md)
- [TEİAŞ — Aylık Elektrik Üretim-Tüketim Raporları](https://www.teias.gov.tr/tr-TR/aylik-elektrik-uretim-tuketim-raporlari)
- [Ember — Global Electricity Review 2026, metodoloji](https://ember-energy.org/latest-insights/global-electricity-review-2026/supporting-materials/)

Raporun bağlamsal yorum kaynakları da [kaynak listesinde](data/sources.md) yer alır.
