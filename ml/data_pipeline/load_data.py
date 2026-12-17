import os
import glob
import pandas as pd
from typing import Optional, List

def load_raw_data(
    raw_dir: str, 
    target_column: str = "label", 
    sample_size: Optional[int] = None,
    chunk_size: Optional[int] = None
) -> pd.DataFrame:
    """
    Loads raw CSV files from directory into a Pandas DataFrame.
    Supports row sample limit and chunk reading.
    """
    if not os.path.exists(raw_dir):
        raise FileNotFoundError(f"Raw directory does not exist: {raw_dir}")
        
    csv_files = glob.glob(os.path.join(raw_dir, "*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in {raw_dir}")
        
    dfs = []
    rows_loaded = 0
    
    for fpath in csv_files:
        if sample_size is not None and rows_loaded >= sample_size:
            break
            
        remaining_budget = (sample_size - rows_loaded) if sample_size is not None else None
        
        if chunk_size and (remaining_budget is None or remaining_budget > chunk_size):
            chunks = []
            for chunk in pd.read_csv(fpath, chunksize=chunk_size):
                if remaining_budget is not None and len(chunk) > remaining_budget:
                    chunk = chunk.iloc[:remaining_budget]
                chunks.append(chunk)
                rows_loaded += len(chunk)
                if remaining_budget is not None and rows_loaded >= sample_size:
                    break
            if chunks:
                dfs.append(pd.concat(chunks, ignore_index=True))
        else:
            df = pd.read_csv(fpath, nrows=remaining_budget)
            rows_loaded += len(df)
            dfs.append(df)
            
    if not dfs:
        raise ValueError("Failed to load any data from CSV files.")
        
    combined = pd.concat(dfs, ignore_index=True)
    
    # Standardize target column name case if needed
    if target_column not in combined.columns:
        match = [c for c in combined.columns if c.lower() == target_column.lower()]
        if match:
            combined = combined.rename(columns={match[0]: target_column})
            
    return combined
