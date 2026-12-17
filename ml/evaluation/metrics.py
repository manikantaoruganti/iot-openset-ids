import numpy as np
from sklearn.metrics import f1_score, precision_score, recall_score, confusion_matrix, roc_auc_score
from typing import Dict, Any, List

def compute_classification_metrics(y_true: np.ndarray, y_pred: np.ndarray, labels: List[int] = None) -> Dict[str, Any]:
    """
    Computes classification metrics for known network traffic evaluation.
    """
    macro_f1 = f1_score(y_true, y_pred, average='macro', zero_division=0)
    weighted_f1 = f1_score(y_true, y_pred, average='weighted', zero_division=0)
    macro_precision = precision_score(y_true, y_pred, average='macro', zero_division=0)
    macro_recall = recall_score(y_true, y_pred, average='macro', zero_division=0)
    
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    
    return {
        "macro_f1": float(macro_f1),
        "weighted_f1": float(weighted_f1),
        "precision": float(macro_precision),
        "recall": float(macro_recall),
        "confusion_matrix": cm.tolist()
    }

def compute_rejection_metrics(
    y_known_true: np.ndarray,
    y_known_rejected: np.ndarray,
    y_unknown_rejected: np.ndarray,
    normal_label_idx: int = 0
) -> Dict[str, Any]:
    """
    Computes research metrics for open-set unknown attack rejection:
    - Unknown Attack Detection Rate (Recall on held-out attacks)
    - Normal Traffic False Rejection Rate
    - Known Attack Rejection Rate
    """
    total_unknown = len(y_unknown_rejected)
    unknown_rejected_count = int(np.sum(y_unknown_rejected))
    unknown_detection_rate = float(unknown_rejected_count / total_unknown) if total_unknown > 0 else 0.0
    
    # Split known samples into normal vs known attack
    normal_mask = (y_known_true == normal_label_idx)
    known_attack_mask = ~normal_mask
    
    total_normal = int(np.sum(normal_mask))
    normal_false_rejections = int(np.sum(y_known_rejected[normal_mask])) if total_normal > 0 else 0
    normal_false_rejection_rate = float(normal_false_rejections / total_normal) if total_normal > 0 else 0.0
    
    total_known_attacks = int(np.sum(known_attack_mask))
    known_attack_rejections = int(np.sum(y_known_rejected[known_attack_mask])) if total_known_attacks > 0 else 0
    known_attack_rejection_rate = float(known_attack_rejections / total_known_attacks) if total_known_attacks > 0 else 0.0
    
    return {
        "unknown_attack_detection_rate": unknown_detection_rate,
        "normal_false_rejection_rate": normal_false_rejection_rate,
        "known_attack_rejection_rate": known_attack_rejection_rate,
        "total_unknown_samples": total_unknown,
        "unknown_rejected_count": unknown_rejected_count,
        "total_normal_samples": total_normal,
        "normal_false_rejections_count": normal_false_rejections
    }
