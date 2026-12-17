import numpy as np
import pandas as pd
from typing import Dict, Tuple, List, Any, Optional
from sklearn.model_selection import train_test_split

def perform_experimental_split(
    df: pd.DataFrame,
    target_column: str,
    held_out_attacks: List[str],
    normal_label: str = "BenignTraffic",
    test_size: float = 0.2,
    val_size: float = 0.1,
    group_column: Optional[str] = None,
    random_seed: int = 42
) -> Dict[str, pd.DataFrame]:
    """
    Performs leakage-free splitting for Open-Set / Held-Out Attack evaluation:
    1. Holds out selected attack categories entirely into 'test_unknown_heldout'.
    2. Splits known traffic (normal + remaining attack classes) into:
       - train
       - val
       - test_known
    3. Checks for duplicate feature leakage across splits and records metrics.
    """
    np.random.seed(random_seed)
    
    available_labels = set(df[target_column].unique())
    missing_held_out = [h for h in held_out_attacks if h not in available_labels]
    
    if missing_held_out:
        raise ValueError(f"Requested held-out attack categories do not exist in dataset: {missing_held_out}. Available labels: {sorted(list(available_labels))}")
        
    # Split held-out attacks
    unknown_df = df[df[target_column].isin(held_out_attacks)].reset_index(drop=True)
    known_df = df[~df[target_column].isin(held_out_attacks)].reset_index(drop=True)
    
    if known_df.empty:
        raise ValueError("No known traffic remaining after excluding held-out attacks!")
        
    # Group-aware splitting if group column exists and is valid
    if group_column and group_column in known_df.columns and known_df[group_column].nunique() > 5:
        unique_groups = known_df[group_column].unique()
        train_grps, test_grps = train_test_split(unique_groups, test_size=test_size, random_state=random_seed)
        train_grps, val_grps = train_test_split(train_grps, test_size=val_size / (1.0 - test_size), random_state=random_seed)
        
        train_df = known_df[known_df[group_column].isin(train_grps)].reset_index(drop=True)
        val_df = known_df[known_df[group_column].isin(val_grps)].reset_index(drop=True)
        test_known_df = known_df[known_df[group_column].isin(test_grps)].reset_index(drop=True)
    else:
        # Fallback to Stratified train/val/test split
        train_val_df, test_known_df = train_test_split(
            known_df,
            test_size=test_size,
            stratify=known_df[target_column],
            random_state=random_seed
        )
        
        val_relative_size = val_size / (1.0 - test_size)
        train_df, val_df = train_test_split(
            train_val_df,
            test_size=val_relative_size,
            stratify=train_val_df[target_column],
            random_state=random_seed
        )
        
        train_df = train_df.reset_index(drop=True)
        val_df = val_df.reset_index(drop=True)
        test_known_df = test_known_df.reset_index(drop=True)

    # Diagnostic leakage check for duplicate feature rows across splits
    feature_cols = [c for c in df.columns if c != target_column and c != group_column]
    train_hashes = set(pd.util.hash_pandas_object(train_df[feature_cols], index=False))
    test_known_hashes = set(pd.util.hash_pandas_object(test_known_df[feature_cols], index=False))
    unknown_hashes = set(pd.util.hash_pandas_object(unknown_df[feature_cols], index=False))
    
    known_overlap = len(train_hashes.intersection(test_known_hashes))
    unknown_overlap = len(train_hashes.intersection(unknown_hashes))
    
    split_summary = {
        "train_size": len(train_df),
        "val_size": len(val_df),
        "test_known_size": len(test_known_df),
        "test_unknown_heldout_size": len(unknown_df),
        "train_test_feature_overlap_count": known_overlap,
        "train_unknown_feature_overlap_count": unknown_overlap
    }
    
    return {
        "train": train_df,
        "val": val_df,
        "test_known": test_known_df,
        "test_unknown_heldout": unknown_df,
        "summary": split_summary
    }
