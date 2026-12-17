import pytest
import pandas as pd
from ml.data_pipeline.split_data import perform_experimental_split

def test_experimental_splitting_heldout_exclusion():
    df = pd.DataFrame({
        "feat1": list(range(20)),
        "label": ["BenignTraffic"] * 10 + ["DDoS-UDP_Flood"] * 5 + ["DDoS-ICMP_Flood"] * 5
    })
    
    splits = perform_experimental_split(
        df,
        target_column="label",
        held_out_attacks=["DDoS-ICMP_Flood"],
        test_size=0.2,
        val_size=0.1,
        random_seed=42
    )
    
    train_labels = set(splits["train"]["label"].unique())
    unknown_labels = set(splits["test_unknown_heldout"]["label"].unique())
    
    assert "DDoS-ICMP_Flood" not in train_labels
    assert "DDoS-ICMP_Flood" in unknown_labels
