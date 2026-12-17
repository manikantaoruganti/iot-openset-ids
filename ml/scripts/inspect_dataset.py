import argparse
import yaml
import json
from ml.data_pipeline.inspect_dataset import inspect_raw_csvs

def main():
    parser = argparse.ArgumentParser(description="Inspect IoT Network Flow Dataset CSVs")
    parser.add_argument("--config", type=str, default="configs/default.yaml", help="Path to config file")
    args = parser.parse_args()

    with open(args.config, "r") as f:
        config = yaml.safe_load(f)

    raw_dir = config["dataset"]["raw_dir"]
    target_column = config["dataset"]["target_column"]
    
    print(f"--- Inspecting raw CSV files in '{raw_dir}' ---")
    summary = inspect_raw_csvs(raw_dir, target_column=target_column)
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
