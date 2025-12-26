"""
Evaluasyon metrikleri modülü.
Precision, Recall, F1 ölçümleri için fonksiyonlar.
"""

import numpy as np
from typing import Dict, List


def precision_recall_f1(predicted: set, gold: set):
    """
    Precision, Recall ve F1 skorlarını hesaplar.
    
    Args:
        predicted: Tahmin edilen set
        gold: Altın standart (truth) set
    
    Returns:
        dict: precision, recall, f1 skorları
    """
    # True Positives: Her iki sette de olanlar
    tp = len(predicted & gold)
    
    # False Positives: Sadece tahminde olanlar
    fp = len(predicted - gold)
    
    # False Negatives: Sadece altın standartta olanlar
    fn = len(gold - predicted)
    
    # Precision
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    
    # Recall
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    
    # F1 Score
    f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "tp": tp,
        "fp": fp,
        "fn": fn
    }


def pr_at_labels(pred_labels: Dict, gold_labels: Dict):
    """
    Etiket bazında precision/recall hesaplar.
    
    Args:
        pred_labels: Tahmin edilen etiketler dict'i
        gold_labels: Altın standart etiketler dict'i
    
    Returns:
        dict: Etiket bazında metrikler
    """
    results = {}
    
    # Her etiket tipi için ayrı ayrı hesapla
    all_labels = set(pred_labels.keys()) | set(gold_labels.keys())
    
    for label_type in all_labels:
        pred_set = set(pred_labels.get(label_type, []))
        gold_set = set(gold_labels.get(label_type, []))
        
        metrics = precision_recall_f1(pred_set, gold_set)
        results[label_type] = metrics
    
    return results


def overall_metrics(pred_labels_list: List[Dict], gold_labels_list: List[Dict]):
    """
    Tüm dökümanlar üzerinden genel metrikleri hesaplar.
    
    Args:
        pred_labels_list: Tahmin edilen etiketler listesi
        gold_labels_list: Altın standart etiketler listesi
    
    Returns:
        dict: Genel metrikler
    """
    if len(pred_labels_list) != len(gold_labels_list):
        raise ValueError("Liste uzunlukları eşit olmalı!")
    
    # Tüm etiketler için toplam TP, FP, FN
    all_labels = set()
    for labels in pred_labels_list + gold_labels_list:
        all_labels.update(labels.keys())
    
    total_metrics = {label: {"tp": 0, "fp": 0, "fn": 0} for label in all_labels}
    
    # Her döküman için hesapla ve topla
    for pred, gold in zip(pred_labels_list, gold_labels_list):
        doc_metrics = pr_at_labels(pred, gold)
        for label, metrics in doc_metrics.items():
            total_metrics[label]["tp"] += metrics["tp"]
            total_metrics[label]["fp"] += metrics["fp"]
            total_metrics[label]["fn"] += metrics["fn"]
    
    # Genel precision/recall/f1 hesapla
    overall_results = {}
    for label, counts in total_metrics.items():
        tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
        
        overall_results[label] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "tp": tp,
            "fp": fp,
            "fn": fn
        }
    
    return overall_results


def print_metrics(metrics_dict: Dict, title="Evaluasyon Sonuçları"):
    """
    Metrikleri güzel bir şekilde yazdırır.
    
    Args:
        metrics_dict: Metrikler dict'i
        title: Başlık
    """
    print(f"\n{'='*60}")
    print(f"{title}")
    print('='*60)
    
    # Başlık satırı
    print(f"{'Etiket':<20} {'Precision':<12} {'Recall':<12} {'F1':<12} {'TP':<6} {'FP':<6} {'FN':<6}")
    print('-'*60)
    
    # Her etiket için satır
    for label, metrics in metrics_dict.items():
        print(f"{label:<20} "
              f"{metrics['precision']:<12.4f} "
              f"{metrics['recall']:<12.4f} "
              f"{metrics['f1']:<12.4f} "
              f"{metrics['tp']:<6} "
              f"{metrics['fp']:<6} "
              f"{metrics['fn']:<6}")
    
    print('='*60)


def write_metrics_to_file(metrics_dict: Dict, filename="eval_results.txt"):
    """
    Metrikleri dosyaya yazar.
    
    Args:
        metrics_dict: Metrikler dict'i
        filename: Dosya adı
    """
    with open(filename, "w", encoding="utf-8") as f:
        f.write("Evaluasyon Sonuçları\n")
        f.write("="*60 + "\n")
        f.write(f"{'Etiket':<20} {'Precision':<12} {'Recall':<12} {'F1':<12}\n")
        f.write("-"*60 + "\n")
        
        for label, metrics in metrics_dict.items():
            f.write(f"{label:<20} "
                   f"{metrics['precision']:<12.4f} "
                   f"{metrics['recall']:<12.4f} "
                   f"{metrics['f1']:<12.4f}\n")
        
        f.write("="*60 + "\n")


if __name__ == "__main__":
    # Test
    print("Evaluasyon Metrikleri Testi\n")
    
    # Örnek 1: Tek döküman
    pred = {
        "tarih": ["2024-01-15", "2024-01-16"],
        "madde": ["Madde 1", "Madde 2"],
        "taraf": ["ŞİRKET_A", "KİŞİ_B"]
    }
    
    gold = {
        "tarih": ["2024-01-15"],
        "madde": ["Madde 1", "Madde 2", "Madde 3"],
        "taraf": ["ŞİRKET_A"]
    }
    
    metrics = pr_at_labels(pred, gold)
    print_metrics(metrics, "Örnek 1: Tek Döküman")
    
    # Örnek 2: Birden fazla döküman
    pred_list = [
        {"tarih": ["2024-01-15"], "madde": ["Madde 1"]},
        {"tarih": ["2024-02-01"], "taraf": ["ŞİRKET_A"]}
    ]
    
    gold_list = [
        {"tarih": ["2024-01-15"], "madde": ["Madde 1", "Madde 2"]},
        {"tarih": ["2024-02-01"], "taraf": ["ŞİRKET_A", "KİŞİ_B"]}
    ]
    
    overall = overall_metrics(pred_list, gold_list)
    print_metrics(overall, "Örnek 2: Çoklu Döküman (Overall)")

