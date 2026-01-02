"""
RSÜ Tabanlı JPEG Sıkıştırma - İnteraktif Demo
==============================================
Bu program, projenin tüm özelliklerini interaktif olarak test etmenizi sağlar.

Çalıştırma: python main.py
"""

import os
import sys

# Modülleri import et
from rsu import RSU
from randomness_tests import RandomnessTests
from quant_table import generate_rsu_quant_table, JPEG_STANDARD_LUMA_QUANT, save_quant_table_visual
from jpeg_pipeline import jpeg_compress, save_image, calculate_psnr, calculate_ssim
import numpy as np


def temizle_ekran():
    """Ekranı temizler"""
    os.system('cls' if os.name == 'nt' else 'clear')


def bekle():
    """Kullanıcının enter tuşuna basmasını bekler"""
    input("\n[Enter tuşuna basarak devam edin...]")


def ana_menu():
    """Ana menüyü gösterir"""
    print("\n" + "=" * 60)
    print("   RSÜ TABANLI JPEG SIKIŞTIRMA - İNTERAKTİF DEMO")
    print("=" * 60)
    print("""
    1. 🎲 Rastgele Sayı Üret (RSÜ Testi)
    2. 📊 İstatistiksel Testleri Çalıştır
    3. 📋 Quantization Tablosu Üret ve Göster
    4. 🖼️  JPEG Sıkıştırma Testi Yap
    5. 🔄 Tam Değerlendirme (Hepsini Çalıştır)
    6. ❌ Çıkış
    """)
    print("-" * 60)


def rsu_demo():
    """RSÜ demo fonksiyonu"""
    temizle_ekran()
    print("\n" + "=" * 60)
    print("   🎲 RASTGELE SAYI ÜRETECİ (RSÜ) DEMOsu")
    print("=" * 60)
    
    # Seed al
    try:
        seed_input = input("\nSeed değeri girin (varsayılan: 42): ").strip()
        seed = int(seed_input) if seed_input else 42
    except ValueError:
        seed = 42
        print("Geçersiz değer, varsayılan seed (42) kullanılıyor.")
    
    rsu = RSU(seed)
    
    print(f"\n✓ RSÜ oluşturuldu! Seed: {seed}")
    print("-" * 40)
    
    # Rastgele tam sayılar
    print("\n📌 10 Rastgele Tam Sayı (0-100 arası):")
    for i in range(10):
        sayi = rsu.next_int(0, 100)
        print(f"   {i+1}. sayı: {sayi}")
    
    # Rastgele ondalıklı sayılar
    print("\n📌 5 Rastgele Ondalıklı Sayı (0.0-1.0 arası):")
    for i in range(5):
        sayi = rsu.next_float()
        print(f"   {i+1}. sayı: {sayi:.6f}")
    
    # Rastgele bitler
    print("\n📌 50 Rastgele Bit:")
    bits = rsu.generate_bits(50)
    bit_str = ''.join(str(b) for b in bits)
    print(f"   {bit_str}")
    print(f"   0 sayısı: {bits.count(0)}, 1 sayısı: {bits.count(1)}")
    
    # Tek/çift kontrolü gösterimi
    print("\n📌 Tek/Çift Kontrolü Örneği:")
    rsu2 = RSU(seed)
    for i in range(5):
        raw = rsu2._generate_raw()
        tip = "TEK" if raw & 1 else "ÇİFT"
        print(f"   Sayı: {raw % 1000:3d}... → {tip}")
    
    bekle()


def istatistik_demo():
    """İstatistiksel testler demo"""
    temizle_ekran()
    print("\n" + "=" * 60)
    print("   📊 İSTATİSTİKSEL TESTLER")
    print("=" * 60)
    
    # Seed al
    try:
        seed_input = input("\nSeed değeri girin (varsayılan: 12345): ").strip()
        seed = int(seed_input) if seed_input else 12345
    except ValueError:
        seed = 12345
    
    # Bit sayısı al
    try:
        bit_input = input("Kaç bit üretilsin? (varsayılan: 10000): ").strip()
        bit_count = int(bit_input) if bit_input else 10000
        bit_count = min(bit_count, 100000)  # Maksimum 100K
    except ValueError:
        bit_count = 10000
    
    print(f"\n⏳ {bit_count:,} bit üretiliyor...")
    rsu = RSU(seed)
    bitstream = rsu.generate_bitstream(bit_count)
    
    zeros = bitstream.count('0')
    ones = bitstream.count('1')
    print(f"✓ Bit dizisi üretildi!")
    print(f"   0 sayısı: {zeros:,} ({zeros/bit_count*100:.2f}%)")
    print(f"   1 sayısı: {ones:,} ({ones/bit_count*100:.2f}%)")
    
    print("\n⏳ Testler çalıştırılıyor...")
    tester = RandomnessTests(bitstream=bitstream)
    results = tester.run_all_tests()
    
    print("\n" + "-" * 60)
    print("TEST SONUÇLARI:")
    print("-" * 60)
    
    for name, res in results['tests'].items():
        passed = res.get('passed', False)
        status = "✓ BAŞARILI" if passed else "✗ BAŞARISIZ"
        p_val = res.get('p_value', 0)
        test_name = res.get('test_name', name)
        
        print(f"\n   {test_name}")
        print(f"   Sonuç: {status}")
        print(f"   P-değeri: {p_val:.6f}")
        if 'interpretation' in res:
            print(f"   Yorum: {res['interpretation'][:60]}...")
    
    print("\n" + "-" * 60)
    passed_count = results['summary']['passed']
    total_count = passed_count + results['summary']['failed']
    print(f"GENEL SONUÇ: {passed_count}/{total_count} test başarılı")
    
    if passed_count == total_count:
        print("🎉 Tüm testler başarılı! RSÜ istatistiksel açıdan rastgele.")
    else:
        print("⚠️ Bazı testler başarısız. Daha fazla bit veya farklı seed deneyin.")
    
    bekle()


def quant_demo():
    """Quantization tablosu demo"""
    temizle_ekran()
    print("\n" + "=" * 60)
    print("   📋 QUANTİZATİON TABLOSU ÜRETİCİ")
    print("=" * 60)
    
    # Seed al
    try:
        seed_input = input("\nSeed değeri girin (varsayılan: 42): ").strip()
        seed = int(seed_input) if seed_input else 42
    except ValueError:
        seed = 42
    
    print(f"\n⏳ Seed {seed} ile tablo üretiliyor...")
    rsu_table = generate_rsu_quant_table(seed)
    std_table = JPEG_STANDARD_LUMA_QUANT
    
    print("\n" + "-" * 60)
    print("RSÜ TABANLI QUANTİZATİON TABLOSU (8x8):")
    print("-" * 60)
    for row in rsu_table:
        print("  " + "  ".join(f"{v:3d}" for v in row))
    
    print(f"\n  Ortalama değer: {rsu_table.mean():.2f}")
    print(f"  Min: {rsu_table.min()}, Max: {rsu_table.max()}")
    
    print("\n" + "-" * 60)
    print("STANDART JPEG LUMA TABLOSU (Karşılaştırma için):")
    print("-" * 60)
    for row in std_table:
        print("  " + "  ".join(f"{v:3d}" for v in row))
    
    print(f"\n  Ortalama değer: {std_table.mean():.2f}")
    
    # Görsel kaydet
    output_dir = '../outputs/quant_tables'
    os.makedirs(output_dir, exist_ok=True)
    save_quant_table_visual(rsu_table, f'{output_dir}/demo_quant_{seed}.png', f'RSU Quant (Seed={seed})')
    print(f"\n✓ Görsel kaydedildi: outputs/quant_tables/demo_quant_{seed}.png")
    
    bekle()


def jpeg_demo():
    """JPEG sıkıştırma demo"""
    temizle_ekran()
    print("\n" + "=" * 60)
    print("   🖼️  JPEG SIKIŞTIRMA TESTİ")
    print("=" * 60)
    
    # Seed al
    try:
        seed_input = input("\nSeed değeri girin (varsayılan: 42): ").strip()
        seed = int(seed_input) if seed_input else 42
    except ValueError:
        seed = 42
    
    # Test görüntüsü seç
    print("\nTest görüntüsü seçin:")
    print("  1. Gradient (Geçişli renk)")
    print("  2. Checkerboard (Dama tahtası)")
    print("  3. Noise (Rastgele gürültü)")
    
    try:
        choice = input("\nSeçiminiz (1-3, varsayılan: 1): ").strip()
        choice = int(choice) if choice else 1
    except ValueError:
        choice = 1
    
    # Test görüntüsü oluştur
    print("\n⏳ Test görüntüsü oluşturuluyor...")
    
    if choice == 2:
        # Checkerboard
        img = np.zeros((64, 64), dtype=np.float32)
        for i in range(64):
            for j in range(64):
                img[i, j] = 255 if (i // 8 + j // 8) % 2 else 0
        img_name = "Checkerboard"
    elif choice == 3:
        # Noise
        rsu = RSU(seed + 1000)
        img = np.array([rsu.next_int(0, 255) for _ in range(64*64)]).reshape(64, 64).astype(np.float32)
        img_name = "Noise"
    else:
        # Gradient
        img = np.zeros((64, 64), dtype=np.float32)
        for i in range(64):
            for j in range(64):
                img[i, j] = (i + j) * 2 % 256
        img_name = "Gradient"
    
    print(f"✓ {img_name} görüntüsü oluşturuldu (64x64 piksel)")
    
    # Quantization tabloları
    rsu_table = generate_rsu_quant_table(seed)
    std_table = JPEG_STANDARD_LUMA_QUANT
    
    # Sıkıştır
    print("\n⏳ Sıkıştırma işlemi yapılıyor...")
    rsu_result = jpeg_compress(img, rsu_table)
    std_result = jpeg_compress(img, std_table)
    
    # Sonuçları hesapla
    rsu_psnr = calculate_psnr(img, rsu_result['reconstructed'])
    rsu_ssim = calculate_ssim(img, rsu_result['reconstructed'])
    std_psnr = calculate_psnr(img, std_result['reconstructed'])
    std_ssim = calculate_ssim(img, std_result['reconstructed'])
    
    print("\n" + "-" * 60)
    print("SIKIŞTIRMA SONUÇLARI:")
    print("-" * 60)
    print(f"\n{'Metrik':<15} {'RSU Tablosu':<20} {'Standart JPEG':<20}")
    print("-" * 60)
    print(f"{'PSNR':<15} {rsu_psnr:<20.4f} {std_psnr:<20.4f}")
    print(f"{'SSIM':<15} {rsu_ssim:<20.4f} {std_ssim:<20.4f}")
    print(f"{'Sparsity':<15} {rsu_result['stats']['sparsity']:<20.4f} {std_result['stats']['sparsity']:<20.4f}")
    
    # Fark
    psnr_diff = rsu_psnr - std_psnr
    print(f"\n{'PSNR Farkı:':<15} {psnr_diff:+.4f} dB")
    
    if psnr_diff > 0:
        print("→ RSU tablosu bu görüntü için daha iyi performans gösterdi!")
    else:
        print("→ Standart JPEG tablosu bu görüntü için daha iyi performans gösterdi.")
    
    # Görüntüleri kaydet
    output_dir = '../outputs/jpeg_results'
    os.makedirs(output_dir, exist_ok=True)
    save_image(img, f'{output_dir}/demo_original.png')
    save_image(rsu_result['reconstructed'], f'{output_dir}/demo_rsu.png')
    save_image(std_result['reconstructed'], f'{output_dir}/demo_std.png')
    
    print(f"\n✓ Görüntüler kaydedildi: outputs/jpeg_results/demo_*.png")
    
    bekle()


def tam_degerlendirme():
    """Tam değerlendirme"""
    temizle_ekran()
    print("\n" + "=" * 60)
    print("   🔄 TAM DEĞERLENDİRME")
    print("=" * 60)
    
    from evaluate import run_full_evaluation
    
    print("\n⏳ Tüm testler çalıştırılıyor...")
    print("   Bu işlem biraz zaman alabilir.\n")
    
    results = run_full_evaluation()
    
    print("\n✓ Tüm sonuçlar 'outputs' klasörüne kaydedildi!")
    
    bekle()


def main():
    """Ana program döngüsü"""
    while True:
        temizle_ekran()
        ana_menu()
        
        try:
            secim = input("Seçiminizi yapın (1-6): ").strip()
            
            if secim == '1':
                rsu_demo()
            elif secim == '2':
                istatistik_demo()
            elif secim == '3':
                quant_demo()
            elif secim == '4':
                jpeg_demo()
            elif secim == '5':
                tam_degerlendirme()
            elif secim == '6':
                print("\n👋 Programdan çıkılıyor. Hoşça kalın!")
                sys.exit(0)
            else:
                print("\n⚠️ Geçersiz seçim! 1-6 arası bir sayı girin.")
                bekle()
        except KeyboardInterrupt:
            print("\n\n👋 Program sonlandırıldı.")
            sys.exit(0)
        except Exception as e:
            print(f"\n❌ Hata oluştu: {e}")
            bekle()


if __name__ == "__main__":
    main()
