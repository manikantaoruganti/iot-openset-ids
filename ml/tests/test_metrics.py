import numpy as np
from ml.evaluation.metrics import compute_classification_metrics, compute_rejection_metrics

def test_compute_classification_metrics():
    y_true = np.array([0, 1, 0, 1])
    y_pred = np.array([0, 1, 0, 0])
    metrics = compute_classification_metrics(y_true, y_pred)
    assert "macro_f1" in metrics
    assert "confusion_matrix" in metrics

def test_compute_rejection_metrics():
    y_known_true = np.array([0, 0, 1, 1]) # 0 = normal, 1 = known attack
    y_known_rejected = np.array([False, True, False, False]) # 1 normal false rejection
    y_unknown_rejected = np.array([True, True, True]) # 3 unknown attacks rejected
    
    m = compute_rejection_metrics(y_known_true, y_known_rejected, y_unknown_rejected, normal_label_idx=0)
    assert m["unknown_attack_detection_rate"] == 1.0
    assert m["normal_false_rejection_rate"] == 0.5
