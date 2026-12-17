import argparse
import json
import pandas as pd
from ml.inference.predictor import IoTInferencePredictor, ModelNotFoundError

def main():
    parser = argparse.ArgumentParser(description="Predict on network flow sample")
    parser.add_argument("--csv", type=str, help="Path to input CSV file for prediction")
    args = parser.parse_args()

    try:
        predictor = IoTInferencePredictor()
    except ModelNotFoundError as e:
        print(f"Error initializing predictor: {e}")
        return

    if args.csv:
        df = pd.read_csv(args.csv, nrows=10)
    else:
        # Synthetic test sample input
        sample = [{
            "flow_duration": 12.5,
            "header_length": 40,
            "packet_count": 120,
            "byte_count": 15000,
            "syn_flag_number": 1,
            "ack_flag_number": 0
        }]
        df = pd.DataFrame(sample)

    results = predictor.predict(df)
    print("=== Inference Results ===")
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
