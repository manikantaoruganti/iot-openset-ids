import pandas as pd
import numpy as np
from typing import List, Tuple
from sklearn.preprocessing import StandardScaler, RobustScaler, MinMaxScaler

class FeaturePreprocessor:
    """
    Fits and applies scaling transformations to continuous network flow features.
    Saves feature order and scaling parameters to ensure identical inference preprocessing.
    """
    def __init__(self, scaling_method: str = "standard"):
        self.scaling_method = scaling_method
        self.feature_names: List[str] = []
        
        if scaling_method == "standard":
            self.scaler = StandardScaler()
        elif scaling_method == "robust":
            self.scaler = RobustScaler()
        elif scaling_method == "minmax":
            self.scaler = MinMaxScaler()
        else:
            raise ValueError(f"Unsupported scaling method: {scaling_method}")
            
        self.is_fitted = False

    def fit(self, df: pd.DataFrame, feature_columns: List[str]) -> "FeaturePreprocessor":
        self.feature_names = list(feature_columns)
        X = df[self.feature_names].values.astype(np.float32)
        self.scaler.fit(X)
        self.is_fitted = True
        return self

    def transform(self, df: pd.DataFrame) -> np.ndarray:
        if not self.is_fitted:
            raise RuntimeError("FeaturePreprocessor must be fitted before calling transform().")
            
        # Enforce exact feature order
        missing_cols = [c for c in self.feature_names if c not in df.columns]
        if missing_cols:
            raise KeyError(f"Input DataFrame is missing required feature columns: {missing_cols}")
            
        X = df[self.feature_names].values.astype(np.float32)
        # Handle residual NaNs or Inf gracefully during inference
        X = np.nan_to_num(X, nan=0.0, posinf=1e6, neginf=-1e6)
        return self.scaler.transform(X)

    def fit_transform(self, df: pd.DataFrame, feature_columns: List[str]) -> np.ndarray:
        self.fit(df, feature_columns)
        return self.transform(df)
