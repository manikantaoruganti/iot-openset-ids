import argparse
import yaml
import os
import numpy as np
import pandas as pd
from ml.data_pipeline.prepare_dataset import prepare_pipeline_data

def generate_synthetic_iot_data(output_dir: str = "data/raw", num_rows: int = 1000):
    """
    Generates synthetic IoT traffic CSV exclusively for local CPU testing & smoke tests.
    Does NOT masquerade as real dataset.
    """
    os.makedirs(output_dir, exist_ok=True)
    np.random.seed(42)
    
    labels = ["BenignTraffic", "DDoS-UDP_Flood", "DDoS-ICMP_Flood", "Mirai-greeth_flood", "Vulnerability_Scan"]
    probs = [0.6, 0.15, 0.1, 0.1, 0.05]
    
    data = {
        "flow_duration": np.random.exponential(scale=10.0, size=num_rows),
        "header_length": np.random.randint(20, 60, size=num_rows),
        "packet_count": np.random.poisson(lam=15, size=num_rows),
        "byte_count": np.random.poisson(lam=1200, size=num_rows),
        "syn_flag_number": np.random.binomial(n=1, p=0.2, size=num_rows),
        "ack_flag_number": np.random.binomial(n=1, p=0.8, size=num_rows),
        "session_id": np.random.randint(100, 110, size=num_rows),
        "label": np.random.choice(labels, size=num_rows, p=probs)
    }
    
    df = pd.DataFrame(data)
    fpath = os.path.join(output_dir, "synthetic_iot_sample.csv")
    df.to_csv(fpath, index=False)
    print(f"Generated synthetic test dataset at: {fpath}")

def main():
    parser = argparse.ArgumentParser(description="Prepare IoT Network Dataset Split and Artifacts")
    parser.add_argument("--config", type=str, default="configs/default.yaml", help="Path to default config")
    parser.add_argument("--synthetic", action="store_true", help="Generate synthetic test CSV if raw data is missing")
    args = parser.parse_args()

    with open(args.config, "r") as f:
        config = yaml.safe_load(f)

    raw_dir = config["dataset"]["raw_dir"]
    if args.synthetic or not os.path.exists(raw_dir) or len(os.listdir(raw_dir)) == 0:
        generate_synthetic_iot_data(raw_dir)

    print("--- Preparing Dataset Pipeline ---")
    results = prepare_pipeline_data(config)
    print("Dataset preparation complete! Artifacts saved.")

if __name__ == "__main__":
    main()
