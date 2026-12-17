
from pathlib import Path
import pandas as pd
import numpy as np
import json

ROOT = Path(r"C:\Users\ADMIN\IOT sentinel ai\data")
OUT = ROOT / "reports"
OUT.mkdir(exist_ok=True)

CHUNK_SIZE = 100_000
report = {}

for name in ["train.csv", "validation.csv", "test.csv"]:
    path = ROOT / name
    print(f"\nAuditing {name}...")
    labels = {}
    rows = 0
    missing_labels = 0
    invalid_numeric = 0
    missing_by_column = {}
    constant_candidates = None
    columns = None

    for chunk in pd.read_csv(path, chunksize=CHUNK_SIZE):
        rows += len(chunk)
        columns = chunk.columns.tolist()

        y = chunk["label"].astype("string").str.strip()
        missing_labels += int(y.isna().sum() + (y == "").sum())
        counts = y.value_counts(dropna=False)
        for label, count in counts.items():
            key = "<MISSING>" if pd.isna(label) else str(label)
            labels[key] = labels.get(key, 0) + int(count)

        X = chunk.drop(columns=["label"])
        numeric = X.apply(pd.to_numeric, errors="coerce")
        invalid_numeric += int(numeric.isna().sum().sum())
        invalid_numeric += int(
            np.isinf(numeric.to_numpy(dtype=np.float64)).sum()
        )

        miss = chunk.isna().sum()
        for col, count in miss.items():
            missing_by_column[col] = (
                missing_by_column.get(col, 0) + int(count)
            )

        constants = set(X.columns[X.nunique(dropna=False) <= 1])
        constant_candidates = (
            constants if constant_candidates is None
            else constant_candidates & constants
        )

    report[name] = {
        "rows": rows,
        "columns": len(columns or []),
        "label_counts": labels,
        "missing_labels": missing_labels,
        "numeric_nan_or_infinite_cells": invalid_numeric,
        "missing_values_by_column": missing_by_column,
        "constant_feature_candidates": sorted(constant_candidates or []),
    }

    print("Rows:", rows)
    print("Classes:")
    for label, count in sorted(labels.items(), key=lambda item: -item[1]):
        print(f"  {label}: {count}")
    print("Missing labels:", missing_labels)
    print("Numeric NaN/infinite cells:", invalid_numeric)
    print("Constant feature candidates:",
          sorted(constant_candidates or []))

with open(OUT / "dataset_audit.json", "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2)

print(f"\nReport saved to {OUT / 'dataset_audit.json'}")

