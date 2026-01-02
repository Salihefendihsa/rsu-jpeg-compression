"""
RSÜ - Rastgele Sayı Üreteci Modülü
===================================
Bu modül, özgün tasarlanmış bir rastgele sayı üreteci algoritması içerir.
Deterministik fakat istatistiksel olarak rastgele davranan bir yapıya sahiptir.

Tasarım Prensipleri:
- Seed tabanlı deterministik üretim
- XOR, modüler aritmetik ve bit karıştırma teknikleri
- Tek/çift kontrolü ile ek entropi
- Uzun bit dizileri üretme kapasitesi

Yazar: BSG Final Projesi
Tarih: 2026
"""

import struct


class RSU:
    """
    Özgün Rastgele Sayı Üreteci (RSU) Sınıfı
    
    Bu sınıf, bilinen algoritmaları (LCG, Mersenne Twister vb.) birebir
    kopyalamadan, özgün bir tasarım ile rastgele sayı üretir.
    
    Algoritma Özellikleri:
    - 64-bit dahili durum (state)
    - Çoklu karıştırma (whitening) adımları
    - XOR tabanlı bit manipülasyonu
    - Modüler çarpma ve toplama kombinasyonu
    """
    
    # Algoritma sabitleri (büyük asal sayılar ve özel değerler)
    _PRIME_A = 0x5851F42D4C957F2D  # Karıştırma için asal sayı
    _PRIME_B = 0x14057B7EF767814F  # İkincil karıştırma sabiti
    _MIXER_CONST = 0x9E3779B97F4A7C15  # Altın oran tabanlı sabit
    _ROTATE_LEFT = 17  # Sol rotasyon miktarı
    _ROTATE_RIGHT = 23  # Sağ rotasyon miktarı
    _MASK_64 = 0xFFFFFFFFFFFFFFFF  # 64-bit maske
    
    def __init__(self, seed: int = None):
        """
        RSU nesnesini başlatır.
        
        Args:
            seed: Başlangıç değeri (None ise varsayılan kullanılır)
        """
        if seed is None:
            seed = 0xDEADBEEFCAFEBABE  # Varsayılan seed
        
        # Seed'i 64-bit sınırlarında tut
        self._seed = seed & self._MASK_64
        
        # Dahili durumu başlat
        self._state = self._initialize_state(self._seed)
        
        # İterasyon sayacı (ek entropi için)
        self._counter = 0
        
        # Önceki değer (otokorelasyon azaltma)
        self._previous = 0
        
        # Warmup: İlk birkaç değeri at (başlangıç bias'ını azalt)
        self._warmup(16)
    
    def _initialize_state(self, seed: int) -> int:
        """
        Seed'den dahili durumu başlatır.
        
        Seed değerini birden fazla adımda karıştırarak
        başlangıç durumunu oluşturur.
        
        Args:
            seed: Başlangıç değeri
            
        Returns:
            Başlatılmış dahili durum
        """
        state = seed
        
        # Adım 1: XOR ile karıştırma
        state ^= (state >> 33)
        state = (state * self._PRIME_A) & self._MASK_64
        
        # Adım 2: Ek karıştırma
        state ^= (state >> 29)
        state = (state * self._PRIME_B) & self._MASK_64
        
        # Adım 3: Son karıştırma
        state ^= (state >> 32)
        
        # Sıfır durumunu önle
        if state == 0:
            state = self._MIXER_CONST
        
        return state
    
    def _rotate_left_64(self, value: int, shift: int) -> int:
        """64-bit değeri sola döndürür."""
        shift = shift % 64
        return ((value << shift) | (value >> (64 - shift))) & self._MASK_64
    
    def _rotate_right_64(self, value: int, shift: int) -> int:
        """64-bit değeri sağa döndürür."""
        shift = shift % 64
        return ((value >> shift) | (value << (64 - shift))) & self._MASK_64
    
    def _mix_function(self, value: int) -> int:
        """
        Değeri karıştırma fonksiyonu.
        
        Bu fonksiyon, girdideki düzenlilikleri kırmak için
        çoklu XOR ve aritmetik işlemler uygular.
        
        Args:
            value: Karıştırılacak değer
            
        Returns:
            Karıştırılmış değer
        """
        # Tek/çift kontrolü ile farklı işlem yolları
        if value & 1:  # Tek sayı
            value = self._rotate_left_64(value, self._ROTATE_LEFT)
            value ^= self._PRIME_A
        else:  # Çift sayı
            value = self._rotate_right_64(value, self._ROTATE_RIGHT)
            value ^= self._PRIME_B
        
        # Modüler toplama
        value = (value + self._MIXER_CONST) & self._MASK_64
        
        # XOR shift karıştırma
        value ^= (value >> 17)
        value ^= (value << 31) & self._MASK_64
        value ^= (value >> 8)
        
        return value
    
    def _warmup(self, iterations: int):
        """
        Başlangıç bias'ını azaltmak için warmup yapar.
        
        Args:
            iterations: Warmup iterasyon sayısı
        """
        for _ in range(iterations):
            self._generate_raw()
    
    def _generate_raw(self) -> int:
        """
        Ham 64-bit rastgele sayı üretir.
        
        Bu fonksiyon, algoritmanın çekirdeğidir ve her çağrıda
        yeni bir rastgele değer üretir.
        
        Returns:
            64-bit rastgele sayı
        """
        # Adım 1: Mevcut durumu karıştır
        self._state = self._mix_function(self._state)
        
        # Adım 2: Sayaç ile XOR (otokorelasyonu azalt)
        self._counter = (self._counter + 1) & self._MASK_64
        mixed = self._state ^ self._counter
        
        # Adım 3: Önceki değer ile karıştır
        mixed = (mixed + self._previous) & self._MASK_64
        mixed = self._rotate_left_64(mixed, 7)
        
        # Adım 4: Çoklu XOR shift
        output = mixed
        output ^= (output >> 12)
        output ^= (output << 25) & self._MASK_64
        output ^= (output >> 27)
        
        # Adım 5: Modüler çarpma ile son karıştırma
        output = (output * self._PRIME_A) & self._MASK_64
        
        # Önceki değeri güncelle
        self._previous = output
        
        # Durumu güncelle (feedback)
        self._state ^= output
        self._state = (self._state * self._PRIME_B + self._counter) & self._MASK_64
        
        return output
    
    def next_int(self, min_val: int = 0, max_val: int = 2**32 - 1) -> int:
        """
        Belirtilen aralıkta rastgele tam sayı üretir.
        
        Args:
            min_val: Minimum değer (dahil)
            max_val: Maksimum değer (dahil)
            
        Returns:
            Aralıkta rastgele tam sayı
        """
        if min_val > max_val:
            raise ValueError("min_val, max_val'dan büyük olamaz")
        
        if min_val == max_val:
            return min_val
        
        range_size = max_val - min_val + 1
        raw = self._generate_raw()
        
        return min_val + (raw % range_size)
    
    def next_float(self) -> float:
        """
        0.0 ile 1.0 arasında rastgele ondalıklı sayı üretir.
        
        Returns:
            [0.0, 1.0) aralığında rastgele float
        """
        raw = self._generate_raw()
        return (raw & 0x1FFFFFFFFFFFFF) / (1 << 53)
    
    def next_bit(self) -> int:
        """
        Tek bir rastgele bit (0 veya 1) üretir.
        
        Returns:
            0 veya 1
        """
        raw = self._generate_raw()
        
        # Orta bitleri XOR'layarak daha iyi dağılım elde et
        bit = (raw >> 32) ^ (raw >> 17) ^ raw
        return bit & 1
    
    def generate_bits(self, count: int) -> list:
        """
        Belirtilen sayıda rastgele bit üretir.
        
        Args:
            count: Üretilecek bit sayısı
            
        Returns:
            Bit listesi (0 ve 1'lerden oluşan)
        """
        if count <= 0:
            raise ValueError("Bit sayısı pozitif olmalıdır")
        
        bits = []
        
        # Her raw değerden birden fazla bit çıkar (verimlilik için)
        while len(bits) < count:
            raw = self._generate_raw()
            
            # 64-bit değerden 64 bit çıkar
            for i in range(min(64, count - len(bits))):
                # Farklı pozisyonlardan bit al ve XOR'la
                bit_pos = (i * 7 + 3) % 64
                bit = (raw >> bit_pos) & 1
                bits.append(bit)
        
        return bits[:count]
    
    def generate_bytes(self, count: int) -> bytes:
        """
        Belirtilen sayıda rastgele byte üretir.
        
        Args:
            count: Üretilecek byte sayısı
            
        Returns:
            Rastgele byte dizisi
        """
        if count <= 0:
            raise ValueError("Byte sayısı pozitif olmalıdır")
        
        result = bytearray()
        
        while len(result) < count:
            raw = self._generate_raw()
            # 64-bit değerden 8 byte çıkar
            raw_bytes = struct.pack('>Q', raw)
            result.extend(raw_bytes)
        
        return bytes(result[:count])
    
    def generate_bitstream(self, bit_count: int) -> str:
        """
        Belirtilen uzunlukta bit akışı (string) üretir.
        
        Args:
            bit_count: Üretilecek bit sayısı
            
        Returns:
            '0' ve '1' karakterlerinden oluşan string
        """
        bits = self.generate_bits(bit_count)
        return ''.join(str(b) for b in bits)
    
    def get_state(self) -> dict:
        """
        Mevcut RSU durumunu döndürür.
        
        Returns:
            Durum bilgilerini içeren sözlük
        """
        return {
            'seed': self._seed,
            'state': self._state,
            'counter': self._counter,
            'previous': self._previous
        }
    
    def reset(self, seed: int = None):
        """
        RSU'yu sıfırlar.
        
        Args:
            seed: Yeni seed değeri (None ise mevcut seed kullanılır)
        """
        if seed is not None:
            self._seed = seed & self._MASK_64
        
        self._state = self._initialize_state(self._seed)
        self._counter = 0
        self._previous = 0
        self._warmup(16)


def generate_bitstream_to_file(seed: int, bit_count: int, output_path: str):
    """
    Bit akışı üretip dosyaya kaydeder.
    
    Args:
        seed: RSU seed değeri
        bit_count: Üretilecek bit sayısı
        output_path: Çıktı dosya yolu
    """
    rsu = RSU(seed)
    bitstream = rsu.generate_bitstream(bit_count)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(bitstream)
    
    print(f"[RSU] {bit_count} bit '{output_path}' dosyasına kaydedildi.")
    return bitstream


# Test ve örnek kullanım
if __name__ == "__main__":
    print("=" * 60)
    print("RSÜ (Rastgele Sayı Üreteci) Test Programı")
    print("=" * 60)
    
    # RSU oluştur
    seed = 12345
    rsu = RSU(seed)
    
    print(f"\nSeed: {seed}")
    print(f"Başlangıç durumu: {rsu.get_state()}")
    
    # 10 rastgele tamsayı üret
    print("\n10 Rastgele Tamsayı (0-1000):")
    for i in range(10):
        print(f"  {i+1}. {rsu.next_int(0, 1000)}")
    
    # 10 rastgele float üret
    print("\n10 Rastgele Float (0.0-1.0):")
    for i in range(10):
        print(f"  {i+1}. {rsu.next_float():.6f}")
    
    # 50 bit üret
    print("\n50 Rastgele Bit:")
    bits = rsu.generate_bits(50)
    print(f"  {''.join(str(b) for b in bits)}")
    print(f"  0 sayısı: {bits.count(0)}, 1 sayısı: {bits.count(1)}")
    
    # Deterministiklik testi
    print("\n" + "=" * 60)
    print("Deterministiklik Testi:")
    rsu1 = RSU(42)
    rsu2 = RSU(42)
    
    values1 = [rsu1.next_int(0, 100) for _ in range(10)]
    values2 = [rsu2.next_int(0, 100) for _ in range(10)]
    
    print(f"  RSU1: {values1}")
    print(f"  RSU2: {values2}")
    print(f"  Eşleşme: {'✓ Başarılı' if values1 == values2 else '✗ Başarısız'}")
