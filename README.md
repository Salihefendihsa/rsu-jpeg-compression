# RSÜ Tabanlı Dinamik Quantization Tablosu ile JPEG Sıkıştırma Performans Analizi

## Proje Hakkında

Bu proje, özgün tasarlanmış bir Rastgele Sayı Üreteci (RSÜ) algoritması kullanarak:

- Rastgelelik ve istatistiksel kalite testleri
- 8x8 JPEG quantization tablosu üretimi
- JPEG-benzeri sıkıştırma pipeline
- Standart JPEG tablosu ile performans karşılaştırması

yapmaktadır.

## Kurulum

```bash
pip install numpy scipy matplotlib pillow
```

## Proje Yapısı

```
├── src/
│   ├── rsu.py              # Rastgele Sayı Üreteci modülü
│   ├── randomness_tests.py # İstatistiksel testler
│   ├── quant_table.py      # Quantization tablosu üretici
│   ├── jpeg_pipeline.py    # JPEG sıkıştırma akışı
│   └── evaluate.py         # Performans değerlendirme
├── docs/
│   ├── pseudocode.md       # Algoritma pseudocode
│   ├── flowchart.mmd       # Mermaid akış şeması
│   └── report.md           # Proje raporu
├── outputs/
│   ├── rsu_bitstreams/     # Üretilen bit akışları
│   ├── test_results/       # Test sonuçları (JSON/CSV)
│   ├── quant_tables/       # Quantization tabloları
│   └── jpeg_results/       # Sıkıştırma sonuçları
└── README.md
```

## Kullanım

### Tam Değerlendirme (Tüm testler ve sıkıştırma)

```bash
cd src
python evaluate.py
```

### Sadece RSÜ Testi

```bash
cd src
python rsu.py
```

### Sadece İstatistiksel Testler

```bash
cd src
python randomness_tests.py
```

### Sadece Quantization Tablosu

```bash
cd src
python quant_table.py
```

### Sadece JPEG Pipeline

```bash
cd src
python jpeg_pipeline.py
```

## Modüller

### 1. RSÜ (rsu.py)

Özgün rastgele sayı üreteci. XOR, rotasyon ve modüler aritmetik kullanır.

```python
from rsu import RSU

rsu = RSU(seed=42)
print(rsu.next_int(0, 100))      # 0-100 arası rastgele
print(rsu.next_float())           # 0.0-1.0 arası
print(rsu.generate_bits(10))      # 10 rastgele bit
```

### 2. İstatistiksel Testler (randomness_tests.py)

Monobit, Ki-Kare, Runs ve Otokorelasyon testleri.

```python
from randomness_tests import RandomnessTests

tester = RandomnessTests(bitstream="01010110...")
results = tester.run_all_tests()
tester.save_results_json("sonuclar.json")
```

### 3. Quantization Tablosu (quant_table.py)

RSÜ'den 8x8 quantization tablosu üretir.

```python
from quant_table import generate_rsu_quant_table

table = generate_rsu_quant_table(seed=42)
print(table)
```

### 4. JPEG Pipeline (jpeg_pipeline.py)

DCT tabanlı sıkıştırma ve geri oluşturma.

```python
from jpeg_pipeline import run_pipeline

results = run_pipeline("image.png", rsu_seed=42)
```

## Örnek Çıktı

```
============================================================
RSÜ TABANLI JPEG SIKIŞTIRMA PERFORMANS ANALİZİ
============================================================

[1] RSÜ Bit Akışı Üretimi
----------------------------------------
  Seed: 42
  Bit sayısı: 100,000

[2] İstatistiksel Testler
----------------------------------------
  ✓ Monobit (Frekans) Testi
  ✓ Ki-Kare Testi
  ✓ Runs (Mislin) Testi
  ✓ Otokorelasyon Testi

[3] Quantization Tabloları
----------------------------------------
  RSU tablo ortalaması: XX.XX
  Standart tablo ortalaması: 57.38

[4] JPEG Sıkıştırma Testi
----------------------------------------
  İşlendi: gradient.png
  İşlendi: checkerboard.png
  İşlendi: noise.png

[5] Performans Karşılaştırması
----------------------------------------
Görüntü         Metrik     RSU          Standart     Fark      
------------------------------------------------------------
gradient        PSNR       XX.XXXX      XX.XXXX      +X.XXXX
gradient        SSIM       X.XXXX       X.XXXX       +X.XXXX
...

============================================================
Değerlendirme tamamlandı!
============================================================
```

## Lisans

Bu proje akademik amaçlarla hazırlanmıştır.

## Yazar

BSG Final Projesi - 2026
