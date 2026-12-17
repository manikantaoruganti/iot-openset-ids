import pytest
import pandas as pd
import numpy as np
from ml.data_pipeline.validate_data import validate_schema, DataValidationError, check_data_integrity
from ml.data_pipeline.clean_data import clean_dataset

def test_validate_schema_missing_target():
    df = pd.DataFrame({"col1": [1, 2], "col2": [3, 4]})
    with pytest.raises(DataValidationError, match="Target label column 'label' is missing"):
        validate_schema(df, target_column="label")

def test_clean_dataset_infinite_and_nan():
    df = pd.DataFrame({
        "feat1": [1.0, np.nan, np.inf, 4.0],
        "feat2": [10.0, 20.0, 30.0, np.nan],
        "label": ["BenignTraffic", "BenignTraffic", "DDoS-UDP_Flood", "BenignTraffic"]
    })
    cleaned, stats = clean_dataset(df, target_column="label", handle_missing="median")
    assert not cleaned["feat1"].isna().any()
    assert not np.isinf(cleaned["feat1"]).any()
    assert len(cleaned) == 4
