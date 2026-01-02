"""
Performans Değerlendirme Modülü
================================
RSU tabanlı ve standart JPEG quantization karşılaştırması.
PSNR, SSIM, sıkıştırma oranı ve sparsity analizi.
"""

import os
import json
import numpy as np
from PIL import Image
import matplotlib.pyplot as plt

from rsu import RSU
from randomness_tests import RandomnessTests
from quant_table import generate_rsu_quant_table, JPEG_STANDARD_LUMA_QUANT, save_quant_table_visual
from jpeg_pipeline import (load_image_grayscale, jpeg_compress, 
                           calculate_psnr, calculate_ssim, save_image)


def create_test_images(output_dir: str):
    """Test görüntüleri oluşturur."""
    os.makedirs(output_dir, exist_ok=True)
    
    # 1. Gradient görüntü
    gradient = np.zeros((128, 128), dtype=np.float32)
    for i in range(128):
        for j in range(128):
            gradient[i, j] = (i + j) % 256
    save_image(gradient, f'{output_dir}/gradient.png')
    
    # 2. Checkerboard
    checker = np.zeros((128, 128), dtype=np.float32)
    for i in range(128):
        for j in range(128):
            checker[i, j] = 255 if (i // 8 + j // 8) % 2 else 0
    save_image(checker, f'{output_dir}/checkerboard.png')
    
    # 3. Rastgele gürültü
    rsu = RSU(12345)
    noise = np.array([rsu.next_int(0, 255) for _ in range(128*128)]).reshape(128, 128).astype(np.float32)
    save_image(noise, f'{output_dir}/noise.png')
    
    return ['gradient.png', 'checkerboard.png', 'noise.png']


def run_full_evaluation(output_base: str = '../outputs'):
    """Tam değerlendirme akışını çalıştırır."""
    
    # Dizinleri oluştur
    dirs = {
        'bitstreams': f'{output_base}/rsu_bitstreams',
        'tests': f'{output_base}/test_results',
        'quant': f'{output_base}/quant_tables',
        'jpeg': f'{output_base}/jpeg_results'
    }
    for d in dirs.values():
        os.makedirs(d, exist_ok=True)
    
    print("=" * 60)
    print("RSÜ TABANLI JPEG SIKIŞTIRMA PERFORMANS ANALİZİ")
    print("=" * 60)
    
    # 1. RSÜ Bit Akışı Üretimi
    print("\n[1] RSÜ Bit Akışı Üretimi")
    print("-" * 40)
    seed = 42
    bit_count = 100000
    rsu = RSU(seed)
    bitstream = rsu.generate_bitstream(bit_count)
    
    with open(f"{dirs['bitstreams']}/bitstream_{seed}.txt", 'w') as f:
        f.write(bitstream)
    print(f"  Seed: {seed}")
    print(f"  Bit sayısı: {bit_count:,}")
    
    # 2. İstatistiksel Testler
    print("\n[2] İstatistiksel Testler")
    print("-" * 40)
    tester = RandomnessTests(bitstream=bitstream)
    test_results = tester.run_all_tests()
    
    for name, res in test_results['tests'].items():
        status = "✓" if res.get('passed') else "✗"
        print(f"  {status} {res.get('test_name', name)}")
    
    tester.save_results_json(f"{dirs['tests']}/rsu_tests.json")
    tester.save_results_csv(f"{dirs['tests']}/rsu_tests.csv")
    
    # 3. Quantization Tabloları
    print("\n[3] Quantization Tabloları")
    print("-" * 40)
    rsu_table = generate_rsu_quant_table(seed)
    std_table = JPEG_STANDARD_LUMA_QUANT
    
    save_quant_table_visual(rsu_table, f"{dirs['quant']}/rsu_quant.png", "RSU Quantization")
    save_quant_table_visual(std_table, f"{dirs['quant']}/std_quant.png", "Standart JPEG")
    
    print(f"  RSU tablo ortalaması: {rsu_table.mean():.2f}")
    print(f"  Standart tablo ortalaması: {std_table.mean():.2f}")
    
    # 4. Test Görüntüleri ve JPEG Pipeline
    print("\n[4] JPEG Sıkıştırma Testi")
    print("-" * 40)
    test_images = create_test_images(dirs['jpeg'])
    
    all_results = {}
    
    for img_name in test_images:
        img_path = f"{dirs['jpeg']}/{img_name}"
        original = load_image_grayscale(img_path)
        
        rsu_result = jpeg_compress(original, rsu_table)
        std_result = jpeg_compress(original, std_table)
        
        base_name = img_name.replace('.png', '')
        save_image(rsu_result['reconstructed'], f"{dirs['jpeg']}/{base_name}_rsu.png")
        save_image(std_result['reconstructed'], f"{dirs['jpeg']}/{base_name}_std.png")
        
        all_results[base_name] = {
            'RSU': {
                'PSNR': calculate_psnr(original, rsu_result['reconstructed']),
                'SSIM': calculate_ssim(original, rsu_result['reconstructed']),
                'Sparsity': rsu_result['stats']['sparsity']
            },
            'Standard': {
                'PSNR': calculate_psnr(original, std_result['reconstructed']),
                'SSIM': calculate_ssim(original, std_result['reconstructed']),
                'Sparsity': std_result['stats']['sparsity']
            }
        }
        print(f"  İşlendi: {img_name}")
    
    # 5. Sonuç Raporu
    print("\n[5] Performans Karşılaştırması")
    print("-" * 40)
    print(f"{'Görüntü':<15} {'Metrik':<10} {'RSU':<12} {'Standart':<12} {'Fark':<10}")
    print("-" * 60)
    
    for img_name, results in all_results.items():
        for metric in ['PSNR', 'SSIM', 'Sparsity']:
            rsu_val = results['RSU'][metric]
            std_val = results['Standard'][metric]
            diff = rsu_val - std_val
            print(f"{img_name:<15} {metric:<10} {rsu_val:<12.4f} {std_val:<12.4f} {diff:+.4f}")
    
    # JSON olarak kaydet (numpy tiplerine dikkat)
    def convert_to_json(obj):
        if isinstance(obj, (np.floating, np.float32, np.float64)):
            return float(obj)
        elif isinstance(obj, (np.integer, np.int32, np.int64)):
            return int(obj)
        elif isinstance(obj, dict):
            return {k: convert_to_json(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_to_json(i) for i in obj]
        return obj
    
    with open(f"{dirs['jpeg']}/comparison_results.json", 'w', encoding='utf-8') as f:
        json.dump(convert_to_json(all_results), f, indent=2, ensure_ascii=False)
    
    # Karşılaştırma grafiği
    create_comparison_chart(all_results, f"{dirs['jpeg']}/comparison_chart.png")
    
    print("\n" + "=" * 60)
    print("Değerlendirme tamamlandı!")
    print(f"Sonuçlar '{output_base}' klasörüne kaydedildi.")
    print("=" * 60)
    
    return all_results


def create_comparison_chart(results: dict, output_path: str):
    """Karşılaştırma grafiği oluşturur."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    
    images = list(results.keys())
    x = np.arange(len(images))
    width = 0.35
    
    for idx, metric in enumerate(['PSNR', 'SSIM', 'Sparsity']):
        rsu_vals = [results[img]['RSU'][metric] for img in images]
        std_vals = [results[img]['Standard'][metric] for img in images]
        
        axes[idx].bar(x - width/2, rsu_vals, width, label='RSU', color='#3498db')
        axes[idx].bar(x + width/2, std_vals, width, label='Standart', color='#e74c3c')
        axes[idx].set_xlabel('Görüntü')
        axes[idx].set_ylabel(metric)
        axes[idx].set_title(f'{metric} Karşılaştırması')
        axes[idx].set_xticks(x)
        axes[idx].set_xticklabels(images, rotation=45)
        axes[idx].legend()
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Grafik kaydedildi: {output_path}")


if __name__ == "__main__":
    run_full_evaluation()
