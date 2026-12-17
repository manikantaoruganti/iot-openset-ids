import pandas as pd
import numpy as np
from typing import List, Dict, Any
from ml.data_pipeline.feature_engineering import FeaturePreprocessor

class InferencePreprocessor:
    """
    Inference-time preprocessing wrapper. Ensures raw incoming JSON/DataFrame features
    are formatted, ordered, and transformed using the exact fitted scaling parameters.
    """
    def __init__(self, scaler: FeaturePreprocessor, drop_columns: List[str] = None):
        self.scaler = scaler
        self.drop_columns = drop_columns or []
        self.feature_names = scaler.feature_names

    def process(self, df: pd.DataFrame) -> np.ndarray:
        inp = df.copy()
        
        # Drop metadata columns
        cols_to_drop = [c for c in self.drop_columns if c in inp.columns]
        if cols_to_drop:
            inp = inp.drop(columns=cols_to_drop)
            
        # Ensure missing required feature columns are created with 0.0 or filled
        for col in self.feature_names:
            if col not in inp.columns:
                inp[col] = 0.0
                
        # Transform using fitted scaler (enforces feature order)
        return self.scaler.transform(inp)
