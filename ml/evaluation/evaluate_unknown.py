import numpy as np
import torch
from typing import Dict, Any, List, Optional

from ml.inference.scoring import compute_prediction_scores
from ml.inference.unknown_rejection import UnknownAttackRejectionPolicy
from ml.evaluation.metrics import compute_rejection_metrics

def evaluate_unknown_rejection_performance(
    classifier_model: torch.nn.Module,
    autoencoder_model: Optional[torch.nn.Module],
    rejection_policy: UnknownAttackRejectionPolicy,
    X_test_known: np.ndarray,
    y_test_known: np.ndarray,
    X_test_unknown: np.ndarray,
    normal_class_idx: int = 0
) -> Dict[str, Any]:
    """
    Evaluates unknown attack rejection mechanism across known and held-out attack splits.
    """
    classifier_model.eval()
    
    # 1. Score Known Test Data
    X_k_tensor = torch.tensor(X_test_known, dtype=torch.float32)
    scores_k = compute_prediction_scores(classifier_model, X_k_tensor, autoencoder_model)
    _, is_rej_k, _ = rejection_policy.predict_with_rejection(
        scores_k["predicted_class_idx"],
        scores_k["confidence"],
        scores_k["reconstruction_error"]
    )
    
    # 2. Score Unknown Heldout Attack Test Data
    X_u_tensor = torch.tensor(X_test_unknown, dtype=torch.float32)
    scores_u = compute_prediction_scores(classifier_model, X_u_tensor, autoencoder_model)
    _, is_rej_u, _ = rejection_policy.predict_with_rejection(
        scores_u["predicted_class_idx"],
        scores_u["confidence"],
        scores_u["reconstruction_error"]
    )
    
    metrics = compute_rejection_metrics(
        y_known_true=y_test_known,
        y_known_rejected=is_rej_k,
        y_unknown_rejected=is_rej_u,
        normal_label_idx=normal_class_idx
    )
    
    return metrics
