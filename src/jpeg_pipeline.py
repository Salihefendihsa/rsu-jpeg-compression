"""
JPEG-Benzeri Sıkıştırma Pipeline Modülü
========================================
Bu modül, JPEG benzeri sıkıştırma akışı sağlar:
- 8x8 bloklara ayırma
- DCT uygulama
- Quantization
- Dequantization + IDCT ile geri oluşturma
"""

import numpy as np
from scipy.fftpack import dct, idct
from PIL import Image
from quant_table import JPEG_STANDARD_LUMA_QUANT, generate_rsu_quant_table


def load_image_grayscale(path: str) -> np.ndarray:
    """Görüntüyü gri tonlamalı olarak yükler."""
    img = Image.open(path).convert('L')
    return np.array(img, dtype=np.float32)


def save_image(data: np.ndarray, path: str):
    """Numpy array'i görüntü olarak kaydeder."""
    data = np.clip(data, 0, 255).astype(np.uint8)
    Image.fromarray(data).save(path)
    print(f"[JPEG] Görüntü kaydedildi: {path}")


def pad_image(img: np.ndarray, block_size: int = 8) -> np.ndarray:
    """Görüntüyü blok boyutuna göre padding yapar."""
    h, w = img.shape
    new_h = int(np.ceil(h / block_size) * block_size)
    new_w = int(np.ceil(w / block_size) * block_size)
    padded = np.zeros((new_h, new_w), dtype=img.dtype)
    padded[:h, :w] = img
    return padded


def dct2(block: np.ndarray) -> np.ndarray:
    """2D DCT uygular."""
    return dct(dct(block.T, norm='ortho').T, norm='ortho')


def idct2(block: np.ndarray) -> np.ndarray:
    """2D IDCT uygular."""
    return idct(idct(block.T, norm='ortho').T, norm='ortho')


def quantize(dct_block: np.ndarray, quant_table: np.ndarray) -> np.ndarray:
    """DCT katsayılarını quantize eder."""
    return np.round(dct_block / quant_table.astype(np.float32))


def dequantize(quant_block: np.ndarray, quant_table: np.ndarray) -> np.ndarray:
    """Quantize edilmiş katsayıları geri dönüştürür."""
    return quant_block * quant_table.astype(np.float32)


def count_zeros(blocks: list) -> tuple:
    """Quantize blokları sıfır oranını hesaplar."""
    total = 0
    zeros = 0
    for block in blocks:
        total += block.size
        zeros += np.sum(block == 0)
    return zeros, total, zeros / total if total > 0 else 0


def jpeg_compress(img: np.ndarray, quant_table: np.ndarray) -> dict:
    """
    JPEG benzeri sıkıştırma uygular.
    
    Returns:
        dict: quantized_blocks, reconstructed_image, stats
    """
    # Padding
    padded = pad_image(img)
    h, w = padded.shape
    
    # 128 çıkar (JPEG standardı)
    shifted = padded - 128.0
    
    # 8x8 bloklara ayır ve işle
    quantized_blocks = []
    reconstructed = np.zeros_like(shifted)
    
    for i in range(0, h, 8):
        for j in range(0, w, 8):
            block = shifted[i:i+8, j:j+8]
            
            # DCT
            dct_block = dct2(block)
            
            # Quantize
            quant_block = quantize(dct_block, quant_table)
            quantized_blocks.append(quant_block)
            
            # Dequantize + IDCT
            dequant_block = dequantize(quant_block, quant_table)
            reconstructed[i:i+8, j:j+8] = idct2(dequant_block)
    
    # 128 geri ekle
    reconstructed = reconstructed + 128.0
    
    # Orijinal boyuta kırp
    orig_h, orig_w = img.shape
    reconstructed = reconstructed[:orig_h, :orig_w]
    
    # İstatistikler
    zeros, total, sparsity = count_zeros(quantized_blocks)
    
    return {
        'quantized_blocks': quantized_blocks,
        'reconstructed': reconstructed,
        'stats': {
            'num_blocks': len(quantized_blocks),
            'total_coefficients': total,
            'zero_coefficients': zeros,
            'sparsity': sparsity
        }
    }


def calculate_psnr(original: np.ndarray, compressed: np.ndarray) -> float:
    """PSNR hesaplar."""
    mse = np.mean((original - compressed) ** 2)
    if mse == 0:
        return float('inf')
    return 10 * np.log10(255.0 ** 2 / mse)


def calculate_ssim(original: np.ndarray, compressed: np.ndarray) -> float:
    """Basitleştirilmiş SSIM hesaplar."""
    # Sabitler
    C1 = (0.01 * 255) ** 2
    C2 = (0.03 * 255) ** 2
    
    # İstatistikler
    mu_x = np.mean(original)
    mu_y = np.mean(compressed)
    sigma_x = np.std(original)
    sigma_y = np.std(compressed)
    sigma_xy = np.mean((original - mu_x) * (compressed - mu_y))
    
    # SSIM
    numerator = (2 * mu_x * mu_y + C1) * (2 * sigma_xy + C2)
    denominator = (mu_x**2 + mu_y**2 + C1) * (sigma_x**2 + sigma_y**2 + C2)
    
    return numerator / denominator


def run_pipeline(image_path: str, rsu_seed: int = 42, output_dir: str = '../outputs/jpeg_results'):
    """Tam JPEG pipeline çalıştırır."""
    import os
    os.makedirs(output_dir, exist_ok=True)
    
    # Görüntü yükle
    original = load_image_grayscale(image_path)
    print(f"Görüntü boyutu: {original.shape}")
    
    # RSU tablosu üret
    rsu_table = generate_rsu_quant_table(rsu_seed)
    std_table = JPEG_STANDARD_LUMA_QUANT
    
    # Her iki tablo ile sıkıştır
    rsu_result = jpeg_compress(original, rsu_table)
    std_result = jpeg_compress(original, std_table)
    
    # Sonuçları kaydet
    save_image(rsu_result['reconstructed'], f'{output_dir}/rsu_compressed.png')
    save_image(std_result['reconstructed'], f'{output_dir}/std_compressed.png')
    save_image(original, f'{output_dir}/original.png')
    
    # Metrikler
    results = {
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
    
    return results


if __name__ == "__main__":
    import os
    
    # Test görüntüsü oluştur (eğer yoksa)
    test_dir = '../outputs/jpeg_results'
    os.makedirs(test_dir, exist_ok=True)
    
    # Basit test görüntüsü
    test_img = np.zeros((64, 64), dtype=np.float32)
    for i in range(64):
        for j in range(64):
            test_img[i, j] = (i + j) * 2 % 256
    
    save_image(test_img, f'{test_dir}/test_input.png')
    
    results = run_pipeline(f'{test_dir}/test_input.png', rsu_seed=42)
    
    print("\nSonuçlar:")
    print("-" * 40)
    for method, metrics in results.items():
        print(f"\n{method}:")
        for metric, value in metrics.items():
            print(f"  {metric}: {value:.4f}")
