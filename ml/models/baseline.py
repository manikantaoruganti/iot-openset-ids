from sklearn.ensemble import RandomForestClassifier
from typing import Dict, Any
import numpy as np

class BaselineRandomForest:
    """
    Classical Machine Learning Baseline (Random Forest) for network flow classification.
    """
    def __init__(self, n_estimators: int = 100, max_depth: int = 15, random_state: int = 42):
        self.model = RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            random_state=random_state,
            n_jobs=-1
        )

    def fit(self, X: np.ndarray, y: np.ndarray):
        self.model.fit(X, y)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self.model.predict(X)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return self.model.predict_proba(X)
