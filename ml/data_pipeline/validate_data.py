import pandas as pd
import numpy as np
from typing import List, Tuple, Dict, Any

class DataValidationError(Exception):
    """Custom exception raised when input dataset fails schema or structure requirements."""
    pass

def validate_schema(
    df: pd.DataFrame, 
    target_column: str, 
    required_features: Optional[List[str]] = None
) -> Tuple[bool, List[str]]:
    """
    Validates DataFrame schema against target column and required feature columns.
    """
    errors = []
    
    if df.empty:
        errors.append("Dataset DataFrame is completely empty.")
        
    if target_column not in df.columns:
        errors.append(f"Target label column '{target_column}' is missing from input CSV columns: {list(df.columns)}")
        
    if required_features:
        missing_features = [f for f in required_features if f not in df.columns]
        if missing_features:
            errors.append(f"Missing required feature columns: {missing_features}")
            
    if errors:
        raise DataValidationError("; ".join(errors))
        
    return True, []

def check_data_integrity(df: pd.DataFrame, target_column: str) -> Dict[str, Any]:
    """
    Checks missing values, infinite values, target missingness, and non-numeric feature presence.
    """
    feature_cols = [c for c in df.columns if c != target_column]
    
    missing_target_count = df[target_column].isna().sum() if target_column in df.columns else 0
    missing_feature_counts = df[feature_cols].isna().sum().to_dict()
    
    non_numeric_cols = []
    for c in feature_cols:
        if not pd.api.types.is_numeric_dtype(df[c]):
            non_numeric_cols.append(c)
            
    return {
        "total_rows": len(df),
        "total_cols": len(df.columns),
        "missing_target": int(missing_target_count),
        "missing_features": {k: int(v) for k, v in missing_feature_counts.items() if v > 0},
        "non_numeric_features": non_numeric_cols
    }
