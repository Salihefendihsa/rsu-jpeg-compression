# RSÜ Tabanlı Dinamik Quantization Tablosu ile JPEG Sıkıştırma Performans Analizi

## Proje Raporu

**Yazar:** BSG Final Projesi  
**Tarih:** 2026  
**Dil:** Python  

---

## 1. Giriş

### 1.1 Projenin Amacı

Bu proje, özgün bir Rastgele Sayı Üreteci (RSÜ) algoritması tasarlayarak:

1. Rastgelelik ve istatistiksel kaliteyi test etmeyi,
2. RSÜ çıktısını kullanarak 8x8 JPEG quantization tablosu üretmeyi,
3. Bu tabloyu JPEG-benzeri bir sıkıştırma akışında kullanmayı,
4. Standart JPEG quantization tablosu ile performans karşılaştırması yapmayı amaçlamaktadır.

### 1.2 Motivasyon

JPEG sıkıştırmasında quantization tablosu, görüntü kalitesi ve sıkıştırma oranı arasındaki dengeyi belirleyen kritik bir bileşendir. Standart JPEG tablolarının sabit olması, farklı içerik türleri için optimum performans vermeyebilir. RSÜ tabanlı dinamik tablo üretimi, bu kısıtlamayı aşmak için alternatif bir yaklaşım sunar.

---

## 2. RSÜ Algoritması

### 2.1 Tasarım Prensipleri

Geliştirilen RSÜ algoritması, bilinen hazır algoritmaları (LCG, Mersenne Twister vb.) birebir kopyalamadan, özgün bir tasarım sunmaktadır.

**Temel Özellikler:**

- 64-bit dahili durum (state)
- Seed tabanlı deterministik üretim
- Çoklu karıştırma (whitening) adımları
- XOR, rotasyon ve modüler aritmetik kombinasyonu
- Tek/çift kontrolü ile dinamik işlem yolu

### 2.2 Algoritma Bileşenleri

#### 2.2.1 Sabitler

```python
PRIME_A = 0x5851F42D4C957F2D  # Karıştırma için asal sayı
PRIME_B = 0x14057B7EF767814F  # İkincil karıştırma sabiti
MIXER   = 0x9E3779B97F4A7C15  # Altın oran tabanlı sabit
```

Bu sabitler, iyi dağılım özellikleri gösteren büyük asal sayılar ve matematiksel sabitlerden türetilmiştir.

#### 2.2.2 Karıştırma Fonksiyonu

Karıştırma fonksiyonu, girdideki düzenlilikleri kırmak için:

1. Tek/çift kontrolü ile farklı rotasyon yönleri
2. XOR ile bit karıştırma
3. Modüler toplama
4. Çoklu XOR-shift operasyonları uygular.

#### 2.2.3 Durum Güncellemesi

Her iterasyonda:

- Mevcut durum karıştırılır
- Sayaç ile XOR yapılır (otokorelasyonu azaltır)
- Önceki değer ile karıştırılır (uzun dönem bağımlılığı kırar)
- Geri besleme ile durum güncellenir

### 2.3 Bit Üretimi

Tek bir bit üretmek için:

```python
bit = (raw >> 32) XOR (raw >> 17) XOR raw
return bit AND 1
```

Farklı bit pozisyonlarının XOR'lanması, daha iyi dağılım sağlar.

---

## 3. İstatistiksel Testler

### 3.1 Monobit (Frekans) Testi

**Amaç:** Bit dizisindeki 0 ve 1'lerin yaklaşık eşit sayıda olup olmadığını kontrol eder.

**Yöntem:**

- 0 → -1, 1 → +1 dönüşümü yapılır
- Toplam hesaplanır
- Test istatistiği: S = |Σxi| / √n
- P-değeri: erfc(S / √2)

**Beklenti:** İdeal rastgele dizide, 0 ve 1 oranı %50-%50 civarında olmalıdır.

### 3.2 Ki-Kare (Chi-Square) Testi

**Amaç:** Byte değerlerinin (0-255) uniform dağılıma uygunluğunu test eder.

**Yöntem:**

- Bit dizisi 8-bit bloklara ayrılır
- Her byte değerinin frekansı sayılır
- Beklenen frekans ile karşılaştırılır
- χ² = Σ(O - E)² / E

**Beklenti:** Tüm 256 byte değeri yaklaşık eşit olasılıkla görülmelidir.

### 3.3 Runs (Mislin) Testi

**Amaç:** Ardışık aynı değerlerin (runs) sayısını analiz eder.

**Yöntem:**

- Bit değeri değişimlerini say
- Beklenen run sayısı: E = 2nπ(1-π) + 1
- Z-istatistiği hesapla

**Beklenti:** Aşırı kümeleme veya dağınıklık olmamalıdır.

### 3.4 Otokorelasyon Testi

**Amaç:** Bitler arasındaki bağımlılığı ölçer.

**Yöntem:**

- Lag değeri kadar kaydırılmış dizi ile karşılaştır
- Eşleşen çiftleri say
- Korelasyon katsayısı hesapla

**Beklenti:** Korelasyon sıfıra yakın olmalıdır.

### 3.5 Test Sonuçları (100.000 bit için)

| Test | P-Değeri | Sonuç |
|------|----------|-------|
| Monobit | 0.0842 | ✓ Başarılı (0: 50.27%, 1: 49.73%) |
| Ki-Kare | 0.6475 | ✓ Başarılı (χ² = 245.89) |
| Runs | 0.5269 | ✓ Başarılı (50141 run) |
| Otokorelasyon | 0.3742 | ✓ Başarılı (r = -0.0028) |

**Sonuç:** Tüm 4 test başarıyla geçilmiştir. RSÜ algoritması istatistiksel açıdan yeterli rastgelelik sunmaktadır.

---

## 4. JPEG Quantization Tablosu

### 4.1 Standart JPEG Tablosu

ITU-T T.81 standardında tanımlanan luma quantization tablosu:

```
16  11  10  16  24  40  51  61
12  12  14  19  26  58  60  55
14  13  16  24  40  57  69  56
14  17  22  29  51  87  80  62
18  22  37  56  68 109 103  77
24  35  55  64  81 104 113  92
49  64  78  87 103 121 120 101
72  92  95  98 112 100 103  99
```

**Özellikleri:**

- DC katsayısı (sol üst) düşük değerli
- Yüksek frekans katsayıları (sağ alt) yüksek değerli
- İnsan görsel algısına göre optimize edilmiş

### 4.2 RSÜ Tabanlı Tablo

RSÜ çıktısından 64 değer alınarak:

1. 0-1 aralığına normalize edilir
2. Frekans ağırlıkları uygulanır
3. 1-255 aralığına ölçeklenir
4. Zigzag sırasına göre tabloya yerleştirilir

**Frekans Ağırlıklandırma:**

- Zigzag indeksi arttıkça ağırlık artar
- weight[i,j] = 1.0 + (zigzag_index / 63) × 2.0

Bu sayede JPEG mantığına uygun olarak:

- Düşük frekans (DC) katsayıları küçük
- Yüksek frekans katsayıları daha büyük olur

### 4.3 Zigzag Sıralama

Zigzag tarama, 8×8 blokta DC katsayısından başlayarak
yüksek frekanslara doğru zikzak şeklinde ilerler:

```
 0  1  5  6 14 15 27 28
 2  4  7 13 16 26 29 42
 3  8 12 17 25 30 41 43
 9 11 18 24 31 40 44 53
10 19 23 32 39 45 52 54
20 22 33 38 46 51 55 60
21 34 37 47 50 56 59 61
35 36 48 49 57 58 62 63
```

---

## 5. JPEG Sıkıştırma Pipeline

### 5.1 İşlem Adımları

1. **Blok Ayrımı:** Görüntü 8×8 bloklara ayrılır
2. **Seviye Kaydırma:** Her piksel değerinden 128 çıkarılır
3. **2D DCT:** Her bloka Ayrık Kosinüs Dönüşümü uygulanır
4. **Quantization:** DCT katsayıları quantization tablosuna bölünür ve yuvarlanır
5. **Dequantization:** Quantize katsayılar tabloyla çarpılır
6. **2D IDCT:** Ters DCT uygulanır
7. **Seviye Geri Ekleme:** 128 geri eklenir

### 5.2 Quantization Etkisi

Quantization, DCT katsayılarını tam sayılara yuvarlar. Büyük quantization değerleri:

- Daha fazla bilgi kaybı
- Daha fazla sıfır katsayı (sparsity)
- Daha iyi sıkıştırma oranı
- Daha düşük görüntü kalitesi

sağlar.

---

## 6. Performans Karşılaştırması

### 6.1 Kalite Metrikleri

#### PSNR (Peak Signal-to-Noise Ratio)

```
PSNR = 10 × log₁₀(255² / MSE)
```

- Yüksek değer = Daha iyi kalite
- Tipik "iyi" değer: 30-40 dB

#### SSIM (Structural Similarity Index)

- Yapısal benzerliği ölçer
- -1 ile 1 arasında değer
- 1 = Mükemmel benzerlik

#### Sparsity (Seyreklik)

```
Sparsity = Sıfır Katsayı Sayısı / Toplam Katsayı Sayısı
```

- Yüksek sparsity = Daha iyi sıkıştırılabilirlik

### 6.2 Karşılaştırma Sonuçları

| Görüntü | Metrik | RSU | Standart | Fark |
|---------|--------|-----|----------|------|
| Gradient | PSNR | 41.90 dB | 45.41 dB | -3.51 dB |
| Gradient | SSIM | 0.9992 | 0.9997 | -0.0005 |
| Gradient | Sparsity | 0.9385 | 0.9541 | -0.0156 |
| Checkerboard | PSNR | 40.00 dB | 51.14 dB | -11.14 dB |
| Checkerboard | SSIM | 0.9998 | 0.9999 | -0.0001 |
| Checkerboard | Sparsity | 0.9844 | 0.9844 | 0.0000 |
| Noise | PSNR | 18.97 dB | 22.37 dB | -3.40 dB |
| Noise | SSIM | 0.9285 | 0.9666 | -0.0381 |
| Noise | Sparsity | 0.3820 | 0.2946 | +0.0874 |

### 6.3 Sonuç Yorumu

- **PSNR:** Standart JPEG tablosu tüm görüntülerde daha yüksek PSNR sağlamıştır.
- **SSIM:** Her iki tablo da yüksek yapısal benzerlik sunmaktadır (>0.92).
- **Sparsity:** Noise görüntüsünde RSU tablosu daha yüksek seyreklik üretmiştir, bu da daha iyi sıkıştırma potansiyeli anlamına gelir.

Standart JPEG tablosu, insan görsel algısına göre optimize edildiği için genel olarak daha iyi performans göstermiştir. Ancak RSU tabanlı yaklaşım, belirli içerik türleri için dinamik optimizasyon potansiyeli sunmaktadır.

---

## 7. Sonuç ve Değerlendirme

### 7.1 RSÜ Performansı

Geliştirilen RSÜ algoritması:

- İstatistiksel testleri geçmesi durumunda yeterli rastgelelik sunar
- Deterministik yapısı sayesinde tekrarlanabilir sonuçlar üretir
- Farklı seed değerleri ile farklı quantization tabloları üretilebilir

### 7.2 Quantization Tablosu Karşılaştırması

- RSU tabanlı tablo, dinamik ve seed'e bağlı değerler üretir
- Standart tablo, insan algısına göre optimize edilmiştir
- Performans farkları görüntü içeriğine bağlı olarak değişir

### 7.3 Gelecek Çalışmalar

1. Farklı seed değerlerinin etkisinin analizi
2. Görüntü içeriğine göre adapatif tablo seçimi
3. Entropy coding (Huffman) entegrasyonu
4. Gerçek görüntüler üzerinde kapsamlı test

---

## 8. Kullanım

### 8.1 Kurulum

```bash
pip install numpy scipy matplotlib pillow
```

### 8.2 Çalıştırma

```bash
cd src
python evaluate.py
```

### 8.3 Çıktılar

- `outputs/rsu_bitstreams/` - Bit akışları
- `outputs/test_results/` - İstatistiksel test sonuçları
- `outputs/quant_tables/` - Quantization tabloları
- `outputs/jpeg_results/` - Sıkıştırma sonuçları

---

## Referanslar

1. ITU-T T.81: Digital compression and coding of continuous-tone still images
2. NIST SP 800-22: A Statistical Test Suite for Random and Pseudorandom Number Generators
3. Wallace, G.K.: The JPEG still picture compression standard

---

*Bu rapor, BSG Final Projesi kapsamında hazırlanmıştır.*
