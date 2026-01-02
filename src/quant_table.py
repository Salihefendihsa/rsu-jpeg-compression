"""
JPEG Quantization Tablosu Üretici Modülü
=========================================
Bu modül, RSÜ çıktısından JPEG quantization tablosu üretir.

Özellikler:
- RSÜ'den 64 değer üretimi
- Zigzag sıralama desteği
- Frekans tabanlı ağırlıklandırma (DC düşük, AC yüksek)
- Standart JPEG tablosu karşılaştırması
"""

import numpy as np
import matplotlib.pyplot as plt
from rsu import RSU


# JPEG Standart Luma Quantization Tablosu
JPEG_STANDARD_LUMA_QUANT = np.array([
    [16, 11, 10, 16, 24, 40, 51, 61],
    [12, 12, 14, 19, 26, 58, 60, 55],
    [14, 13, 16, 24, 40, 57, 69, 56],
    [14, 17, 22, 29, 51, 87, 80, 62],
    [18, 22, 37, 56, 68, 109, 103, 77],
    [24, 35, 55, 64, 81, 104, 113, 92],
    [49, 64, 78, 87, 103, 121, 120, 101],
    [72, 92, 95, 98, 112, 100, 103, 99]
], dtype=np.uint8)

# Zigzag sıralama indeksleri (8x8 blok için)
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


def get_frequency_weights() -> np.ndarray:
    """
    JPEG için frekans ağırlıkları döndürür.
    Düşük frekanslar küçük, yüksek frekanslar büyük değer alır.
    """
    weights = np.zeros((8, 8), dtype=np.float32)
    for idx, (i, j) in enumerate(ZIGZAG_ORDER):
        # Zigzag sırası arttıkça ağırlık artar
        weights[i, j] = 1.0 + (idx / 63) * 2.0
    return weights


def generate_rsu_quant_table(seed: int, min_val: int = 1, max_val: int = 255) -> np.ndarray:
    """
    RSÜ kullanarak 8x8 quantization tablosu üretir.
    
    Args:
        seed: RSU seed değeri
        min_val: Minimum quantization değeri
        max_val: Maksimum quantization değeri
    
    Returns:
        8x8 numpy array quantization tablosu
    """
    rsu = RSU(seed)
    quant_table = np.zeros((8, 8), dtype=np.uint8)
    weights = get_frequency_weights()
    
    # 64 rastgele değer üret
    raw_values = [rsu.next_int(0, 1000) for _ in range(64)]
    
    # Değerleri normalize et ve ağırlıkla
    normalized = np.array(raw_values) / 1000.0
    
    for idx, (i, j) in enumerate(ZIGZAG_ORDER):
        # Rastgele değer × frekans ağırlığı
        weighted_value = normalized[idx] * weights[i, j]
        # 1-255 aralığına ölçekle
        scaled = int(min_val + weighted_value * (max_val - min_val) / 3.0)
        quant_table[i, j] = np.clip(scaled, min_val, max_val)
    
    return quant_table


def save_quant_table_visual(quant_table: np.ndarray, filepath: str, title: str = "Quantization Tablosu"):
    """Quantization tablosunu görsel olarak kaydeder."""
    fig, ax = plt.subplots(figsize=(8, 8))
    
    im = ax.imshow(quant_table, cmap='YlOrRd', vmin=1, vmax=255)
    
    # Değerleri hücrelere yaz
    for i in range(8):
        for j in range(8):
            text = ax.text(j, i, quant_table[i, j], ha="center", va="center",
                          color="black" if quant_table[i, j] < 128 else "white", fontsize=10)
    
    ax.set_title(title, fontsize=14)
    ax.set_xticks(range(8))
    ax.set_yticks(range(8))
    plt.colorbar(im, ax=ax, label='Quantization Değeri')
    plt.tight_layout()
    plt.savefig(filepath, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"[QUANT] Tablo kaydedildi: {filepath}")


def save_quant_table_matrix(quant_table: np.ndarray, filepath: str):
    """Quantization tablosunu metin olarak kaydeder."""
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write("8x8 Quantization Tablosu\n")
        f.write("=" * 50 + "\n\n")
        for row in quant_table:
            f.write("  ".join(f"{v:3d}" for v in row) + "\n")
        f.write(f"\nOrtalama: {quant_table.mean():.2f}\n")
        f.write(f"Min: {quant_table.min()}, Max: {quant_table.max()}\n")
    print(f"[QUANT] Matris kaydedildi: {filepath}")


def compare_tables(table1: np.ndarray, table2: np.ndarray) -> dict:
    """İki quantization tablosunu karşılaştırır."""
    return {
        'mean_diff': float(np.abs(table1.astype(float) - table2.astype(float)).mean()),
        'max_diff': int(np.abs(table1.astype(int) - table2.astype(int)).max()),
        'correlation': float(np.corrcoef(table1.flatten(), table2.flatten())[0, 1]),
        'table1_mean': float(table1.mean()),
        'table2_mean': float(table2.mean())
    }


if __name__ == "__main__":
    import os
    os.makedirs('../outputs/quant_tables', exist_ok=True)
    
    print("JPEG Quantization Tablosu Üretici")
    print("=" * 50)
    
    # RSU tabanlı tablo üret
    seed = 42
    rsu_table = generate_rsu_quant_table(seed)
    
    print(f"\nRSU Seed: {seed}")
    print("\nRSU Tabanlı Quantization Tablosu:")
    for row in rsu_table:
        print("  " + "  ".join(f"{v:3d}" for v in row))
    
    print("\nStandart JPEG Luma Tablosu:")
    for row in JPEG_STANDARD_LUMA_QUANT:
        print("  " + "  ".join(f"{v:3d}" for v in row))
    
    # Karşılaştırma
    comparison = compare_tables(rsu_table, JPEG_STANDARD_LUMA_QUANT)
    print(f"\nKarşılaştırma:")
    print(f"  Ortalama Fark: {comparison['mean_diff']:.2f}")
    print(f"  Korelasyon: {comparison['correlation']:.4f}")
    
    # Kaydet
    save_quant_table_visual(rsu_table, '../outputs/quant_tables/rsu_quant.png', 'RSU Quantization')
    save_quant_table_visual(JPEG_STANDARD_LUMA_QUANT, '../outputs/quant_tables/std_quant.png', 'Standart JPEG')
    save_quant_table_matrix(rsu_table, '../outputs/quant_tables/rsu_quant.txt')
