
from pathlib import Path
import pandas as pd
import json

DATA_DIR = Path(r"C:\Users\ADMIN\IOT sentinel ai\data")
REPORT_DIR = DATA_DIR / "reports"
REPORT_DIR.mkdir(exist_ok=True)

report = {}

for filename in ["train.csv", "validation.csv", "test.csv"]:
    path = DATA_DIR / filename
    print(f"\n{'=' * 60}\n{filename}")

    # Read only a small sample first to avoid using excessive RAM.
    sample = pd.read_csv(path, nrows=1000, low_memory=False)
    print("Columns:", len(sample.columns))
    print("Sample shape:", sample.shape)
    print("Column names:", sample.columns.tolist())
    print("\nSample data types:\n", sample.dtypes.value_counts())

    # Locate likely label columns.
    likely_labels = [
        c for c in sample.columns
        if any(word in c.lower() for word in ["label", "attack", "class", "target"])
    ]
    print("\nPossible label columns:", likely_labels)

    report[filename] = {
        "columns": sample.columns.tolist(),
        "sample_rows": len(sample),
        "likely_label_columns": likely_labels,
        "dtypes": {str(k): str(v) for k, v in sample.dtypes.items()},
    }

with open(REPORT_DIR / "schema_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2)

print("\nSchema report saved to:", REPORT_DIR / "schema_report.json")
