import numpy as np
import torch
from typing import Dict, Any, List
from ml.evaluation.metrics import compute_classification_metrics

def evaluate_known_classes(
    model: torch.nn.Module,
    X_test: np.ndarray,
    y_test: np.ndarray,
    class_names: List[str]
) -> Dict[str, Any]:
    """
    Evaluates classifier on known test dataset split.
    """
    model.eval()
    X_tensor = torch.tensor(X_test, dtype=torch.float32)
    with torch.no_grad():
        logits = model(X_tensor)
        preds = torch.argmax(logits, dim=1).numpy()
        
    metrics = compute_classification_metrics(y_test, preds)
    metrics["class_names"] = class_names
    return metrics
