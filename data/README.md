# Veri girdileri

`sector_shares_tuik_tedas.csv`: TÜİK, *İstatistiklerle Türkiye 2025*, Tablo 14.3 (PDF s. 129), kaynak TEDAŞ. 2022–2024 yıllarının net elektrik tüketimi (GWh) ve sektörlerin yayımlanmış yüzde payları elle aktarıldı. Sektör TWh değerleri kodda hesaplanır; paylar bir ondalığa yuvarlandığından sektör toplamı net tüketimle birebir eşleşmeyebilir. Tablonun kaynağı: [TÜİK yayını](https://veriportali.tuik.gov.tr/api/en/data/downloads?p=BINy5hGooLRLYN0QEzCpgdKIKsxhwPP%2FLZWZlvhuzsR5PA39ZcIFuXjPmtOWLBpYRRwjBKCqZw2E7roIxY7tp%2B8P91HmlBmLd%2BzWNwqz19Y%3D&t=y).

`input_manifest.csv`: Raporun hesaplandığı arşivdeki ham dosyaların SHA-256 özetleri ve boyutları. Ham Ember CSV'leri, TÜİK nüfus Excel'i ve TEİAŞ raporları dağıtılmıyor. Aynı veri sürümüyle tekrarlamak için bu dosyaları dışarıdan temin edin; farklı bir sürümle çalıştırıldığında kod uyarı verir.
