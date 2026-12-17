import os
import glob
import pandas as pd
import numpy as np
from typing import Dict, Any, List

def inspect_raw_csvs(raw_dir: str, target_column: str = "label", sample_size: int = 10000) -> Dict[str, Any]:
    """
    Inspects raw CSV files in raw_dir and reports column names, row counts, label distributions,
    missing values, non-finite values, duplicate counts, and memory usage.
    """
    if not os.path.exists(raw_dir):
        raise FileNotFoundError(f"Directory not found: {raw_dir}")
        
    csv_files = glob.glob(os.path.join(raw_dir, "*.csv"))
    if not csv_files:
        return {
            "status": "empty",
            "message": f"No CSV files found in {raw_dir}",
            "file_count": 0
        }
        
    total_rows = 0
    total_memory_bytes = 0
    combined_labels = pd.Series(dtype=object)
    columns_seen = set()
    missing_value_summary = {}
    non_finite_count = 0
    
    sample_dfs = []
    
    for fpath in csv_files:
        file_size = os.path.getsize(fpath)
        total_memory_bytes += file_size
        
        # Read header only first
        header_df = pd.read_csv(fpath, nrows=5)
        columns_seen.update(header_df.columns)
        
        # Count rows and read target sample
        try:
            df_chunk = pd.read_csv(fpath, nrows=sample_size)
            total_rows += len(df_chunk)
            
            if target_column in df_chunk.columns:
                combined_labels = pd.concat([combined_labels, df_chunk[target_column].astype(str)])
            elif target_column.lower() in [c.lower() for c in df_chunk.columns]:
                actual_col = [c for c in df_chunk.columns if c.lower() == target_column.lower()][0]
                combined_labels = pd.concat([combined_labels, df_chunk[actual_col].astype(str)])
                
            sample_dfs.append(df_chunk)
        except Exception as e:
            print(f"Warning: Could not process {fpath}: {e}")

    summary = {
        "status": "success",
        "file_count": len(csv_files),
        "files": [os.path.basename(f) for f in csv_files],
        "total_sampled_rows": total_rows,
        "approximate_raw_size_mb": round(total_memory_bytes / (1024 * 1024), 2),
        "columns_count": len(columns_seen),
        "columns": sorted(list(columns_seen)),
        "target_column": target_column,
        "target_present": target_column in columns_seen or any(c.lower() == target_column.lower() for c in columns_seen),
        "label_distribution": combined_labels.value_counts().to_dict() if not combined_labels.empty else {}
    }
    
    if sample_dfs:
        combined_sample = pd.concat(sample_dfs, axis=0, ignore_index=True)
        numeric_cols = combined_sample.select_dtypes(include=[np.number]).columns
        
        # Count NaNs and Inf
        nan_counts = combined_sample.isna().sum().to_dict()
        inf_counts = {}
        for col in numeric_cols:
            inf_c = np.isinf(combined_sample[col]).sum()
            if inf_c > 0:
                inf_counts[col] = int(inf_c)
                
        duplicate_count = int(combined_sample.duplicated().sum())
        
        summary["sample_duplicates"] = duplicate_count
        summary["missing_value_cols"] = {k: int(v) for k, v in nan_counts.items() if v > 0}
        summary["infinite_value_cols"] = inf_counts

    return summary
