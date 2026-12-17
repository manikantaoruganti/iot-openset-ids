# IoT Sentinel AI — Machine Learning Research Pipeline

Deep Learning-Based IoT Intrusion Detection with Unseen-Attack Rejection (Open-Set Recognition).

## Research Objective

The objective of IoT Sentinel AI is to evaluate network traffic for IoT environments by classifying normal traffic and known attack categories while identifying unknown attack categories excluded during model training.

Experimental validity, leakage prevention, reproducible seeds, threshold tuning on validation splits, and transparent metric reporting are prioritized over unvalidated accuracy claims.

---

## Directory Structure

All ML research code, scripts, configurations, and experiments live exclusively inside `ml/`:

```text
ml/
├── configs/               # YAML configurations for datasets, models, training & eval
├── data/                  # Local data storage (raw, interim, processed)
├── data_pipeline/         # Data loading, schema validation, cleaning, splitting & encoding
├── models/                # PyTorch MLP, Autoencoder, Baseline Random Forest models
├── training/              # Training loops, early stopping, checkpointing
├── inference/             # Preprocessor wrappers, scoring, rejection policies, predictor
├── evaluation/            # Metrics computation, confusion matrix plots, report generation
├── experiments/           # Output metrics JSONs, figures, and logs
├── artifacts/             # Trained model checkpoints, fitted scalers, encoder metadata
├── scripts/               # Executable Python scripts for the complete research workflow
└── tests/                 # pytest suite covering validation, splitting, models & metrics
```

---

## Quickstart & Commands

Execute all commands using `ml/` as the current working directory.

### 1. Setup Virtual Environment

**Windows:**
```powershell
cd ml
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
cd ml
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

### 2. Dataset Acquisition & Placement

The primary intended dataset for this project is **CICIoT2023**:
Official Dataset Page: https://www.unb.ca/cic/datasets/iotdataset-2023.html

1. Download the network flow CSV files from the official UNB website.
2. Place the CSV files inside `ml/data/raw/`.

*(Note: If raw CSV files are absent, running `python scripts/prepare_data.py --synthetic` generates a local synthetic CSV exclusively for CPU smoke testing).*

---

### 3. Workflow Execution Steps

#### Step A: Inspect Dataset Schema
Inspect raw CSV files, missing values, column names, memory usage, and label distribution:
```bash
python scripts/inspect_dataset.py
```

#### Step B: Clean & Prepare Dataset Split
Clean raw flow data, perform experimental splitting with held-out attack category exclusion, fit scaler on training data, and save artifacts:
```bash
python scripts/prepare_data.py --synthetic
```

#### Step C: Train Models & Tune Rejection Thresholds
Train Random Forest baseline, PyTorch MLP classifier, and PyTorch Autoencoder anomaly detector:
```bash
python scripts/train.py --model all
```

#### Step D: Evaluate Open-Set Performance
Evaluate classifier on known test traffic and evaluate unknown attack rejection rate on held-out attacks:
```bash
python scripts/evaluate.py
```

#### Step E: Test Inference Interface
Run single or batch sample prediction with rejection policy:
```bash
python scripts/predict.py
```

---

## Running Test Suite

Run the full pytest suite on CPU with small synthetic fixtures:
```bash
pytest tests/ -v
```

---

## Key Research & Methodology Notes

1. **Held-Out Zero-Day Attacks**: Configured in `configs/default.yaml` (`held_out_attacks`). These labels are completely excluded from the classifier's training split and serve as proxies for zero-day attacks during evaluation.
2. **Validation-Only Threshold Tuning**: Rejection thresholds (confidence percentiles and reconstruction error bounds) are tuned strictly using validation data. Held-out test sets are never accessed during threshold tuning.
3. **No Fake Predictions**: Missing model checkpoints raise explicit `ModelNotFoundError` exceptions rather than returning fabricated outputs.
