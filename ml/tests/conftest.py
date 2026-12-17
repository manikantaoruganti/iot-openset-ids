import pytest
import pandas as pd
import numpy as np
import tempfile
import os
import yaml

@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir

@pytest.fixture
def synthetic_raw_csv(temp_dir):
    data = {
        "flow_duration": [1.0, 2.5, 10.0, 0.5, 100.0, 2.0, 50.0, 1.2, 0.8, 90.0],
        "byte_count": [100, 500, 10000, 50, 50000, 200, 25000, 120, 80, 45000],
        "packet_count": [2, 5, 100, 1, 500, 3, 250, 2, 1, 400],
        "session_id": [1, 1, 2, 2, 3, 3, 4, 4, 5, 5],
        "label": [
            "BenignTraffic", "BenignTraffic", "DDoS-UDP_Flood", "BenignTraffic",
            "DDoS-ICMP_Flood", "BenignTraffic", "Mirai-greeth_flood", "BenignTraffic",
            "DDoS-UDP_Flood", "Vulnerability_Scan"
        ]
    }
    df = pd.DataFrame(data)
    csv_path = os.path.join(temp_dir, "sample.csv")
    df.to_csv(csv_path, index=False)
    return temp_dir, csv_path

@pytest.fixture
def config_dict(temp_dir):
    raw_dir = os.path.join(temp_dir, "raw")
    os.makedirs(raw_dir, exist_ok=True)
    return {
        "dataset": {
            "raw_dir": raw_dir,
            "interim_dir": os.path.join(temp_dir, "interim"),
            "processed_dir": os.path.join(temp_dir, "processed"),
            "target_column": "label",
            "sample_size": None,
            "random_seed": 42,
            "drop_columns": []
        },
        "preprocessing": {
            "handle_missing": "median",
            "handle_infinite": "replace_nan",
            "scaling_method": "standard"
        },
        "experimental_split": {
            "test_size": 0.2,
            "val_size": 0.1,
            "held_out_attacks": ["DDoS-ICMP_Flood", "Mirai-greeth_flood", "Vulnerability_Scan"],
            "normal_label": "BenignTraffic"
        }
    }
