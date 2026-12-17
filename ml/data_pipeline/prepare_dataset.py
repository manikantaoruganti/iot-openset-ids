import os
import joblib
import json
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional

from ml.data_pipeline.load_data import load_raw_data
from ml.data_pipeline.validate_data import validate_schema, check_data_integrity
from ml.data_pipeline.clean_data import clean_dataset
from ml.data_pipeline.feature_engineering import FeaturePreprocessor
from ml.data_pipeline.encode_labels import LabelEncoderMapper
from ml.data_pipeline.split_data import perform_experimental_split

def prepare_pipeline_data(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    End-to-end dataset preparation pipeline:
    Loads -> Validates -> Cleans -> Splits -> Scales Features -> Encodes Labels -> Saves Artifacts.
    """
    ds_cfg = config["dataset"]
    prep_cfg = config["preprocessing"]
    split_cfg = config["experimental_split"]
    
    raw_dir = ds_cfg["raw_dir"]
    target_column = ds_cfg["target_column"]
    sample_size = ds_cfg.get("sample_size")
    
    # 1. Load Raw CSV Data
    df = load_raw_data(raw_dir, target_column=target_column, sample_size=sample_size)
    validate_schema(df, target_column)
    
    # 2. Clean Dataset
    cleaned_df, clean_stats = clean_dataset(
        df,
        target_column=target_column,
        drop_columns=ds_cfg.get("drop_columns", []),
        handle_missing=prep_cfg.get("handle_missing", "median"),
        handle_infinite=prep_cfg.get("handle_infinite", "replace_nan"),
        deduplicate=prep_cfg.get("deduplicate", False)
    )
    
    # 3. Perform Experimental Split
    splits = perform_experimental_split(
        cleaned_df,
        target_column=target_column,
        held_out_attacks=split_cfg["held_out_attacks"],
        normal_label=split_cfg.get("normal_label", "BenignTraffic"),
        test_size=split_cfg.get("test_size", 0.2),
        val_size=split_cfg.get("val_size", 0.1),
        group_column=ds_cfg.get("group_column"),
        random_seed=ds_cfg.get("random_seed", 42)
    )
    
    feature_cols = [c for c in cleaned_df.columns if c != target_column and c != ds_cfg.get("group_column")]
    
    # 4. Fit Feature Scaler ON TRAIN SPLIT ONLY
    scaler = FeaturePreprocessor(scaling_method=prep_cfg.get("scaling_method", "standard"))
    scaler.fit(splits["train"], feature_cols)
    
    # 5. Fit Label Encoder mapping
    all_labels = cleaned_df[target_column].tolist()
    label_encoder = LabelEncoderMapper(normal_label=split_cfg.get("normal_label", "BenignTraffic"))
    label_encoder.fit(all_labels, split_cfg["held_out_attacks"])
    
    # 6. Transform all splits into structured numeric arrays
    processed_splits = {}
    for name in ["train", "val", "test_known", "test_unknown_heldout"]:
        sub_df = splits[name]
        X = scaler.transform(sub_df)
        y = label_encoder.transform(sub_df[target_column].tolist())
        processed_splits[f"X_{name}"] = X
        processed_splits[f"y_{name}"] = y
        processed_splits[f"raw_{name}_df"] = sub_df
        
    # 7. Save Artifacts to artifacts/ and data/processed/
    processed_dir = ds_cfg.get("processed_dir", "data/processed")
    artifacts_dir = "artifacts/preprocessors"
    meta_dir = "artifacts/metadata"
    os.makedirs(processed_dir, exist_ok=True)
    os.makedirs(artifacts_dir, exist_ok=True)
    os.makedirs(meta_dir, exist_ok=True)
    
    joblib.dump(scaler, os.path.join(artifacts_dir, "scaler.joblib"))
    with open(os.path.join(artifacts_dir, "label_encoder.json"), "w") as f:
        json.dump(label_encoder.to_dict(), f, indent=2)
        
    # Save npz arrays
    np.savez_compressed(
        os.path.join(processed_dir, "processed_dataset.npz"),
        X_train=processed_splits["X_train"],
        y_train=processed_splits["y_train"],
        X_val=processed_splits["X_val"],
        y_val=processed_splits["y_val"],
        X_test_known=processed_splits["X_test_known"],
        y_test_known=processed_splits["y_test_known"],
        X_test_unknown=processed_splits["X_test_unknown_heldout"],
        y_test_unknown=processed_splits["y_test_unknown_heldout"]
    )
    
    metadata = {
        "clean_stats": clean_stats,
        "split_summary": splits["summary"],
        "feature_count": len(feature_cols),
        "feature_names": feature_cols,
        "label_encoder": label_encoder.to_dict()
    }
    
    with open(os.path.join(meta_dir, "dataset_metadata.json"), "w") as f:
        json.dump(metadata, f, indent=2)
        
    return {
        "processed_splits": processed_splits,
        "scaler": scaler,
        "label_encoder": label_encoder,
        "metadata": metadata
    }
