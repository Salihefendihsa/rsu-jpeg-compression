"""
RSÜ İstatistiksel Testler Modülü
=================================
Bu modül, RSÜ çıktılarının rastgelelik kalitesini ölçmek için
çeşitli istatistiksel testler içerir.

Uygulanan Testler:
1. Monobit (Frekans) Testi
2. Ki-Kare (Chi-Square) Testi
3. Runs (Mislin) Testi
4. Otokorelasyon Testi
"""

import math
import json
import csv
from collections import Counter
from typing import List, Dict, Any
from scipy import stats
import numpy as np
from rsu import RSU


class RandomnessTests:
    """RSÜ çıktıları için istatistiksel testler sınıfı."""
    
    def __init__(self, bitstream: str = None, bits: List[int] = None):
        if bitstream is not None:
            self.bits = [int(b) for b in bitstream]
        elif bits is not None:
            self.bits = bits
        else:
            self.bits = []
        self.n = len(self.bits)
        self.results = {}
    
    def monobit_test(self) -> Dict[str, Any]:
        """Monobit (Frekans) Testi - 0/1 dağılımını kontrol eder."""
        if self.n == 0:
            return {'error': 'Bit dizisi boş'}
        
        ones = sum(self.bits)
        zeros = self.n - ones
        sum_xi = ones - zeros
        s_obs = abs(sum_xi) / math.sqrt(self.n)
        p_value = math.erfc(s_obs / math.sqrt(2))
        passed = p_value >= 0.01
        
        return {
            'test_name': 'Monobit (Frekans) Testi',
            'total_bits': self.n, 'zeros': zeros, 'ones': ones,
            'zero_ratio': zeros / self.n, 'one_ratio': ones / self.n,
            'test_statistic': s_obs, 'p_value': p_value, 'passed': passed,
            'interpretation': f"{'✓ BAŞARILI' if passed else '✗ BAŞARISIZ'}: 0={zeros/self.n:.2%}, 1={ones/self.n:.2%}"
        }
    
    def chi_square_test(self, block_size: int = 8) -> Dict[str, Any]:
        """Ki-Kare Testi - Byte histogram uniform dağılımını test eder."""
        if self.n < block_size:
            return {'error': 'Yetersiz bit'}
        
        num_blocks = self.n // block_size
        blocks = []
        for i in range(num_blocks):
            start = i * block_size
            block_bits = self.bits[start:start + block_size]
            block_value = int(''.join(str(b) for b in block_bits), 2)
            blocks.append(block_value)
        
        histogram = Counter(blocks)
        num_categories = 2 ** block_size
        expected_freq = num_blocks / num_categories
        
        chi_square = sum(((histogram.get(v, 0) - expected_freq) ** 2) / expected_freq 
                        for v in range(num_categories))
        
        df = num_categories - 1
        p_value = 1 - stats.chi2.cdf(chi_square, df)
        passed = p_value >= 0.01
        
        return {
            'test_name': 'Ki-Kare Testi',
            'num_blocks': num_blocks, 'chi_square_statistic': chi_square,
            'degrees_of_freedom': df, 'p_value': p_value, 'passed': passed,
            'interpretation': f"{'✓ BAŞARILI' if passed else '✗ BAŞARISIZ'}: χ²={chi_square:.2f}"
        }
    
    def runs_test(self) -> Dict[str, Any]:
        """Runs (Mislin) Testi - Ardışık bit dizilerini analiz eder."""
        if self.n == 0:
            return {'error': 'Bit dizisi boş'}
        
        ones = sum(self.bits)
        pi = ones / self.n
        tau = 2 / math.sqrt(self.n)
        
        if abs(pi - 0.5) >= tau:
            return {'test_name': 'Runs Testi', 'passed': False, 
                    'interpretation': '✗ Önkoşul sağlanmadı'}
        
        runs = 1
        for i in range(1, self.n):
            if self.bits[i] != self.bits[i-1]:
                runs += 1
        
        # NIST SP 800-22 formülü
        # Beklenen run sayısı: E(V) = 2n*pi*(1-pi) + 1
        expected_runs = 2 * self.n * pi * (1 - pi) + 1
        
        # Standart sapma: sqrt(2*sqrt(2n)*pi*(1-pi))
        # Daha doğru formül: sqrt(2n*pi*(1-pi)*(1 - 3*pi*(1-pi)))
        product = pi * (1 - pi)
        variance = 2 * self.n * product * (1 - 3 * product + 2 * product)
        if variance <= 0:
            variance = 2 * self.n * product  # Fallback
        std_dev = math.sqrt(variance)
        
        z = abs(runs - expected_runs) / (2 * math.sqrt(2 * self.n) * pi * (1 - pi))
        p_value = math.erfc(z / math.sqrt(2))
        passed = p_value >= 0.01
        
        return {
            'test_name': 'Runs (Mislin) Testi',
            'total_runs': runs, 'expected_runs': expected_runs,
            'z_statistic': z, 'p_value': p_value, 'passed': passed,
            'interpretation': f"{'✓ BAŞARILI' if passed else '✗ BAŞARISIZ'}: {runs} run"
        }
    
    def autocorrelation_test(self, lag: int = 1) -> Dict[str, Any]:
        """Otokorelasyon Testi - Bitler arası bağımlılığı ölçer."""
        if self.n <= lag:
            return {'error': 'Yetersiz bit'}
        
        n_pairs = self.n - lag
        matches = sum(1 for i in range(n_pairs) if self.bits[i] == self.bits[i + lag])
        correlation = (2 * matches - n_pairs) / n_pairs
        expected_matches = n_pairs / 2
        std_dev = math.sqrt(n_pairs / 4)
        z = (matches - expected_matches) / std_dev
        p_value = 2 * (1 - stats.norm.cdf(abs(z)))
        passed = p_value >= 0.01
        
        return {
            'test_name': 'Otokorelasyon Testi',
            'lag': lag, 'correlation_coefficient': correlation,
            'z_statistic': z, 'p_value': p_value, 'passed': passed,
            'interpretation': f"{'✓ BAŞARILI' if passed else '✗ BAŞARISIZ'}: r={correlation:.4f}"
        }
    
    def run_all_tests(self) -> Dict[str, Any]:
        """Tüm testleri çalıştırır."""
        results = {'summary': {'total_bits': self.n, 'passed': 0, 'failed': 0}, 'tests': {}}
        
        for name, func in [('monobit', self.monobit_test), 
                           ('chi_square', lambda: self.chi_square_test(8)),
                           ('runs', self.runs_test),
                           ('autocorrelation', lambda: self.autocorrelation_test(1))]:
            try:
                res = func()
                results['tests'][name] = res
                if res.get('passed'):
                    results['summary']['passed'] += 1
                else:
                    results['summary']['failed'] += 1
            except Exception as e:
                results['tests'][name] = {'error': str(e), 'passed': False}
                results['summary']['failed'] += 1
        
        return results
    
    def save_results_json(self, filepath: str):
        """Sonuçları JSON'a kaydeder."""
        def convert(obj):
            if isinstance(obj, (np.integer, np.floating)):
                return float(obj)
            elif isinstance(obj, np.bool_):
                return bool(obj)
            elif isinstance(obj, dict):
                return {k: convert(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert(i) for i in obj]
            return obj
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(convert(self.run_all_tests()), f, indent=2, ensure_ascii=False)
    
    def save_results_csv(self, filepath: str):
        """Sonuçları CSV'ye kaydeder."""
        results = self.run_all_tests()
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Test', 'Sonuç', 'P-Değeri', 'Yorum'])
            for name, res in results['tests'].items():
                writer.writerow([res.get('test_name', name), 
                               '✓' if res.get('passed') else '✗',
                               f"{res.get('p_value', 0):.6f}",
                               res.get('interpretation', '')])


if __name__ == "__main__":
    import os
    rsu = RSU(12345)
    bits = rsu.generate_bitstream(100000)
    tester = RandomnessTests(bitstream=bits)
    results = tester.run_all_tests()
    
    print("RSÜ İstatistiksel Test Sonuçları")
    print("=" * 50)
    for name, res in results['tests'].items():
        print(f"{res.get('test_name', name)}: {res.get('interpretation', '')}")
    
    os.makedirs('../outputs/test_results', exist_ok=True)
    tester.save_results_json('../outputs/test_results/rsu_tests.json')
    tester.save_results_csv('../outputs/test_results/rsu_tests.csv')
