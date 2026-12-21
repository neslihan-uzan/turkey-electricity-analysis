# Türkiye electricity demand and generation | 2015–2025

Reproducible analysis of annual electricity demand, population-normalized demand, generation mix, January–October 2026 and TEİAŞ comparison.

## Run
Python 3: `pip install -r requirements.txt`, then `python analysis.py '/path/to/raw/data' outputs`.

Input directory: Ember yearly and monthly global CSVs (original filenames), TÜİK Cinsiyete Göre Nüfus XLSX, and seven TEİAŞ annual XLSX files (2019–2025). Raw files are not redistributed. Ember annual archive dated 30 October 2026, monthly archive 18 December 2026 (file timestamps, not release dates). TEİAŞ totals are read from Kaynaklara Göre, column O, English gross demand/generation rows, GWh converted to TWh. Demand is not necessarily net final consumption. Historical revisions and differences in source methodology remain unverified. Population is year-end population. Monthly comparison uses equal ten-month windows. Kitap2 and lower-level dataset excluded. No causal claims are tested.

Sources: https://ember-energy.org/data/ ; https://www.teias.gov.tr/ ; https://data.tuik.gov.tr/ .
