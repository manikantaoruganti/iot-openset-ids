import time
import numpy as np
from typing import Dict, Any
from ml.models.baseline import BaselineRandomForest
from ml.evaluation.metrics import compute_classification_metrics

def train_baseline_model(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    config: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Trains Random Forest baseline model and evaluates on validation set.
    """
    start_time = time.time()
    
    baseline = BaselineRandomForest(
        n_estimators=config.get("n_estimators", 100),
        max_depth=config.get("max_depth", 15),
        random_state=config.get("random_state", 42)
    )
    
    baseline.fit(X_train, y_train)
    train_duration = time.time() - start_time
    
    eval_start = time.time()
    y_val_pred = baseline.predict(X_val)
    inference_duration = time.time() - eval_start
    
    metrics = compute_classification_metrics(y_val, y_val_pred)
    metrics["train_duration_sec"] = train_duration
    metrics["inference_duration_sec"] = inference_duration
    
    return {
        "model": baseline,
        "metrics": metrics
    }
