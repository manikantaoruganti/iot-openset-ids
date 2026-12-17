import pandas as pd
import numpy as np
from typing import List, Tuple, Dict, Any, Optional

def clean_dataset(
    df: pd.DataFrame,
    target_column: str,
    drop_columns: Optional[List[str]] = None,
    handle_missing: str = "median",
    handle_infinite: str = "replace_nan",
    deduplicate: bool = False
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Cleans raw network flow dataset:
    - Drops specified non-feature columns (e.g. IPs, timestamps)
    - Drops rows with missing target labels
    - Replaces infinite values with NaN or boundary values
    - Imputes or drops missing feature values
    - Optionally handles duplicate rows with transparent reporting
    """
    cleaned_df = df.copy()
    stats = {
        "initial_rows": len(df),
        "dropped_target_nan": 0,
        "dropped_duplicates": 0,
        "dropped_non_numeric_cols": [],
        "imputed_missing_cells": 0
    }
    
    # 1. Ensure target label exists and remove NaN labels
    if target_column in cleaned_df.columns:
        nan_label_mask = cleaned_df[target_column].isna()
        stats["dropped_target_nan"] = int(nan_label_mask.sum())
        cleaned_df = cleaned_df[~nan_label_mask].reset_index(drop=True)
        
    # 2. Drop metadata / identifier columns
    if drop_columns:
        cols_to_drop = [c for c in drop_columns if c in cleaned_df.columns]
        cleaned_df = cleaned_df.drop(columns=cols_to_drop)
        
    feature_cols = [c for c in cleaned_df.columns if c != target_column]
    
    # 3. Replace Infinity values
    for col in feature_cols:
        if pd.api.types.is_numeric_dtype(cleaned_df[col]):
            inf_mask = np.isinf(cleaned_df[col])
            if inf_mask.sum() > 0:
                if handle_infinite == "replace_nan":
                    cleaned_df.loc[inf_mask, col] = np.nan
                elif handle_infinite == "drop":
                    cleaned_df = cleaned_df[~inf_mask]
                    
    # Re-evaluate feature cols
    feature_cols = [c for c in cleaned_df.columns if c != target_column]
    
    # 4. Handle non-numeric feature columns
    for col in feature_cols:
        if not pd.api.types.is_numeric_dtype(cleaned_df[col]):
            # Try converting to numeric
            converted = pd.to_numeric(cleaned_df[col], errors='coerce')
            if converted.isna().mean() < 0.5: # If majority is numeric
                cleaned_df[col] = converted
            else:
                cleaned_df = cleaned_df.drop(columns=[col])
                stats["dropped_non_numeric_cols"].append(col)
                
    feature_cols = [c for c in cleaned_df.columns if c != target_column]
    
    # 5. Handle missing feature values
    nan_count = cleaned_df[feature_cols].isna().sum().sum()
    stats["imputed_missing_cells"] = int(nan_count)
    
    if nan_count > 0:
        if handle_missing == "median":
            cleaned_df[feature_cols] = cleaned_df[feature_cols].fillna(cleaned_df[feature_cols].median())
        elif handle_missing == "mean":
            cleaned_df[feature_cols] = cleaned_df[feature_cols].fillna(cleaned_df[feature_cols].mean())
        elif handle_missing == "zero":
            cleaned_df[feature_cols] = cleaned_df[feature_cols].fillna(0.0)
        elif handle_missing == "drop":
            cleaned_df = cleaned_df.dropna(subset=feature_cols)
            
    # 6. Deduplication (configurable with logging)
    if deduplicate:
        before_dup = len(cleaned_df)
        cleaned_df = cleaned_df.drop_duplicates(subset=feature_cols).reset_index(drop=True)
        stats["dropped_duplicates"] = before_dup - len(cleaned_df)
        
    stats["final_rows"] = len(cleaned_df)
    stats["final_feature_count"] = len(cleaned_df.columns) - 1
    
    return cleaned_df, stats
