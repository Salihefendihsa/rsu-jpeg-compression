# RSÜ ve JPEG Quantization Pseudocode

## 1. RSÜ (Rastgele Sayı Üreteci) Algoritması

### 1.1 Başlatma (Initialize)

```
FUNCTION initialize_rsu(seed):
    // Sabitler
    PRIME_A = 0x5851F42D4C957F2D
    PRIME_B = 0x14057B7EF767814F
    MIXER   = 0x9E3779B97F4A7C15
    
    // Seed'i 64-bit sınırla
    seed = seed AND 0xFFFFFFFFFFFFFFFF
    
    // Dahili durumu başlat
    state = seed
    state = state XOR (state >> 33)
    state = (state * PRIME_A) AND MASK_64
    state = state XOR (state >> 29)
    state = (state * PRIME_B) AND MASK_64
    state = state XOR (state >> 32)
    
    // Sıfır durumunu önle
    IF state == 0 THEN
        state = MIXER
    END IF
    
    counter = 0
    previous = 0
    
    // Warmup (başlangıç bias'ını azalt)
    FOR i = 1 TO 16:
        CALL generate_raw()
    END FOR
    
    RETURN state
END FUNCTION
```

### 1.2 Karıştırma Fonksiyonu (Mix Function)

```
FUNCTION mix(value):
    // Tek/çift kontrolü ile farklı işlem yolları
    IF (value AND 1) == 1 THEN    // Tek sayı
        value = ROTATE_LEFT(value, 17)
        value = value XOR PRIME_A
    ELSE                           // Çift sayı
        value = ROTATE_RIGHT(value, 23)
        value = value XOR PRIME_B
    END IF
    
    // Modüler toplama
    value = (value + MIXER) AND MASK_64
    
    // XOR shift karıştırma
    value = value XOR (value >> 17)
    value = value XOR (value << 31)
    value = value XOR (value >> 8)
    
    RETURN value
END FUNCTION
```

### 1.3 Ham Sayı Üretimi (Generate Raw)

```
FUNCTION generate_raw():
    // Adım 1: Durumu karıştır
    state = mix(state)
    
    // Adım 2: Sayaç ile XOR
    counter = counter + 1
    mixed = state XOR counter
    
    // Adım 3: Önceki değer ile karıştır
    mixed = (mixed + previous) AND MASK_64
    mixed = ROTATE_LEFT(mixed, 7)
    
    // Adım 4: XOR shift
    output = mixed
    output = output XOR (output >> 12)
    output = output XOR (output << 25)
    output = output XOR (output >> 27)
    
    // Adım 5: Modüler çarpma
    output = (output * PRIME_A) AND MASK_64
    
    // Geri besleme
    previous = output
    state = state XOR output
    state = (state * PRIME_B + counter) AND MASK_64
    
    RETURN output
END FUNCTION
```

### 1.4 Bit Üretimi

```
FUNCTION generate_bit():
    raw = generate_raw()
    
    // Orta bitleri XOR'la
    bit = (raw >> 32) XOR (raw >> 17) XOR raw
    
    RETURN bit AND 1
END FUNCTION
```

---

## 2. Quantization Tablosu Üretimi

### 2.1 Frekans Ağırlıkları

```
FUNCTION get_frequency_weights():
    weights[8][8] = empty matrix
    
    FOR idx = 0 TO 63:
        (i, j) = ZIGZAG_ORDER[idx]
        // Zigzag sırası arttıkça ağırlık artar
        weights[i][j] = 1.0 + (idx / 63) * 2.0
    END FOR
    
    RETURN weights
END FUNCTION
```

### 2.2 RSU Tabanlı Quantization Tablosu

```
FUNCTION generate_rsu_quant_table(seed, min_val=1, max_val=255):
    rsu = initialize_rsu(seed)
    quant_table[8][8] = empty matrix
    weights = get_frequency_weights()
    
    // 64 rastgele değer üret
    raw_values = []
    FOR i = 0 TO 63:
        raw_values[i] = rsu.next_int(0, 1000)
    END FOR
    
    // Normalize et
    FOR i = 0 TO 63:
        normalized[i] = raw_values[i] / 1000.0
    END FOR
    
    // Zigzag sırasına göre tabloya yerleştir
    FOR idx = 0 TO 63:
        (i, j) = ZIGZAG_ORDER[idx]
        weighted = normalized[idx] * weights[i][j]
        scaled = min_val + weighted * (max_val - min_val) / 3.0
        quant_table[i][j] = CLAMP(scaled, min_val, max_val)
    END FOR
    
    RETURN quant_table
END FUNCTION
```

---

## 3. JPEG Sıkıştırma Pipeline

### 3.1 Sıkıştırma Akışı

```
FUNCTION jpeg_compress(image, quant_table):
    // Padding
    padded = pad_to_multiple_of_8(image)
    height, width = padded.shape
    
    // 128 çıkar
    shifted = padded - 128
    
    quantized_blocks = []
    reconstructed = empty matrix
    
    // 8x8 bloklara ayır
    FOR i = 0 TO height-1 STEP 8:
        FOR j = 0 TO width-1 STEP 8:
            block = shifted[i:i+8, j:j+8]
            
            // DCT uygula
            dct_block = DCT_2D(block)
            
            // Quantize
            quant_block = ROUND(dct_block / quant_table)
            quantized_blocks.append(quant_block)
            
            // Dequantize + IDCT
            dequant_block = quant_block * quant_table
            reconstructed[i:i+8, j:j+8] = IDCT_2D(dequant_block)
        END FOR
    END FOR
    
    // 128 geri ekle
    reconstructed = reconstructed + 128
    
    RETURN quantized_blocks, reconstructed
END FUNCTION
```

### 3.2 Kalite Metrikleri

```
FUNCTION calculate_psnr(original, compressed):
    mse = MEAN((original - compressed)^2)
    IF mse == 0 THEN
        RETURN infinity
    END IF
    RETURN 10 * LOG10(255^2 / mse)
END FUNCTION

FUNCTION calculate_ssim(original, compressed):
    C1 = (0.01 * 255)^2
    C2 = (0.03 * 255)^2
    
    mu_x = MEAN(original)
    mu_y = MEAN(compressed)
    sigma_x = STD(original)
    sigma_y = STD(compressed)
    sigma_xy = COVARIANCE(original, compressed)
    
    numerator = (2 * mu_x * mu_y + C1) * (2 * sigma_xy + C2)
    denominator = (mu_x^2 + mu_y^2 + C1) * (sigma_x^2 + sigma_y^2 + C2)
    
    RETURN numerator / denominator
END FUNCTION
```

---

## 4. Zigzag Sıralama

```
ZIGZAG_ORDER = [
    (0,0), (0,1), (1,0), (2,0), (1,1), (0,2), (0,3), (1,2),
    (2,1), (3,0), (4,0), (3,1), (2,2), (1,3), (0,4), (0,5),
    (1,4), (2,3), (3,2), (4,1), (5,0), (6,0), (5,1), (4,2),
    (3,3), (2,4), (1,5), (0,6), (0,7), (1,6), (2,5), (3,4),
    (4,3), (5,2), (6,1), (7,0), (7,1), (6,2), (5,3), (4,4),
    (3,5), (2,6), (1,7), (2,7), (3,6), (4,5), (5,4), (6,3),
    (7,2), (7,3), (6,4), (5,5), (4,6), (3,7), (4,7), (5,6),
    (6,5), (7,4), (7,5), (6,6), (5,7), (6,7), (7,6), (7,7)
]
```

Bu sıralama, DC katsayısından (0,0) başlayarak yüksek frekanslara (7,7) doğru
zikzak şeklinde ilerler. Bu sayede düşük frekans bileşenleri önce, yüksek
frekans bileşenleri sonra işlenir.
