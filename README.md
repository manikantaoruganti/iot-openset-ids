# IoT Sentinel AI — Deep Learning-Based Open-Set IoT Intrusion Detection System

> **Project Status:** Core ML preprocessing, open-set rejection logic, model loading reliability, and evaluation scripts (Phase 1) are implemented in source code. Scalable database schema/repository foundations (Phase 2) are partially implemented in the data layer, while background job orchestration, full-dataset flow persistence, and server-side search UI wiring remain incomplete. **Runtime execution of tests, offline evaluation, and Docker deployment has not yet been verified in the current environment** due to missing local Python and `node_modules` dependencies.

---

## Table of Contents

- [1. Project Introduction](#1-project-introduction)
- [2. Key Features & Implementation Status](#2-key-features--implementation-status)
- [3. System Architecture & End-to-End Workflow](#3-system-architecture--end-to-end-workflow)
- [4. Machine Learning Methodology](#4-machine-learning-methodology)
- [5. Dataset Documentation](#5-dataset-documentation)
- [6. Technology Stack](#6-technology-stack)
- [7. Repository Structure](#7-repository-structure)
- [8. Installation & Local Setup](#8-installation--local-setup)
- [9. Configuration Reference](#9-configuration-reference)
- [10. API Documentation](#10-api-documentation)
- [11. Dashboard & Frontend](#11-dashboard--frontend)
- [12. Testing & Offline Evaluation](#12-testing--offline-evaluation)
- [13. Deployment (Docker & Nginx)](#13-deployment-docker--nginx)
- [14. Limitations & Future Improvements](#14-limitations--future-improvements)
- [15. Screenshots & Demonstration](#15-screenshots--demonstration)
- [16. License & Acknowledgements](#16-license--acknowledgements)

---

## 1. Project Introduction

**IoT Sentinel AI** (**Deep Learning-Based Open-Set IoT Intrusion Detection System**) is a full-stack machine learning application for analyzing IoT network flow telemetry (CSV captures based on CIC-IoT-2023 features), classifying known benign and malicious traffic categories, and flagging unfamiliar or out-of-distribution flows as potential unknown attacks.

### Problem Statement & Open-Set Motivation

Conventional closed-set intrusion detection classifiers map every incoming network flow to one of the attack or benign classes seen during training. When exposed to zero-day attacks or previously unseen attack variants, closed-set softmax classifiers are forced to assign a known label—often with high confidence—masking novel threats.

IoT Sentinel AI addresses this by pairing:
1. A **PyTorch Multi-Layer Perceptron (`IoTFlowMLP`)** trained on 31 known traffic classes (`BenignTraffic` plus 30 known attack types).
2. A **PyTorch Autoencoder (`IoTFlowAutoencoder`)** trained exclusively on `BenignTraffic` to detect flows that deviate from the benign manifold.
3. A **two-rule open-set rejection policy** combining low softmax confidence rejection across all predictions with benign-manifold reconstruction-error rejection gated specifically on `BenignTraffic` predictions.

### Core Technical Objectives

- Enforce training/inference preprocessing parity across all 46 CIC-IoT-2023 numeric flow features without silent unscaled fallback.
- Prevent benign-trained autoencoder reconstruction error from overriding high-confidence known-attack classifications.
- Separate real PyTorch inference (`MOCK_INFERENCE_MODE=false`) from deterministic development mock mode (`MOCK_INFERENCE_MODE=true`) without silent fallback on model failure.
- Compute genuine classification and open-set rejection metrics from labeled test data (`ml/scripts/evaluate.py`) rather than fabricating metrics from unlabeled inference counts.
- Provide a FastAPI REST API backed by SQLite/SQLAlchemy and a React + Tailwind CSS operational dashboard.

---

## 2. Key Features & Implementation Status

| Capability | Status | Actual Implementation Details |
|---|---|---|
| **CSV Upload & Local Registration** | **Implemented (Partial Validation)** | Streaming 1 MB chunked upload (`POST /api/v1/datasets/upload`) and safe local registration (`POST /api/v1/datasets/register-local`) for `train.csv`, `validation.csv`, `test.csv`, `test_sample.csv`. Validation inspects only the first 50 rows and missing values on the first 10,000 rows. |
| **46-Feature Preprocessing & Schema Checks** | **Implemented** | `PyTorchPredictor.extract_features` enforces exact 46-column order, rejects missing or non-numeric columns (`ValueError` -> HTTP 400), converts `±inf` to `NaN`, imputes with fitted `scaler.mean_`, and scales via `StandardScaler`. Refuses unscaled fallback. |
| **PyTorch MLP Known-Class Classification** | **Implemented** | `IoTFlowMLP` (`46 -> 128 -> 64 -> 32 -> 31`) executes batched `torch.softmax` inference in `eval()` / `torch.no_grad()` mode. |
| **Autoencoder Benign-Manifold Scoring** | **Implemented** | `IoTFlowAutoencoder` (`46 -> 64 -> 32 -> 16 -> 32 -> 64 -> 46`) computes per-sample MSE reconstruction error (`compute_reconstruction_error`). |
| **Open-Set Unknown Attack Rejection** | **Implemented** | Rejects flows when `confidence < conf_threshold` (all classes) OR when `predicted_label == BenignTraffic` and `recon_error > recon_threshold`. *Does not use OpenMax, EVT, or Weibull fitting.* |
| **Strict Model Reliability & Registry** | **Implemented** | When `MOCK_INFERENCE_MODE=false`, model-loading failures raise errors, record `loading_error` status, expose status via `/health` and `/api/v1/models/`, and return HTTP 503 instead of falling back to `MockPredictor`. |
| **Honest Evaluation & Reporting** | **Implemented (Evaluation Unexecuted)** | Fabricated model metrics (`0.892`, `0.041`, `val_acc * 1.03`) and fake report accuracy (`accuracy_overall`) are removed. `ml/scripts/evaluate.py` evaluates real bundles on labeled CSVs; `report_service.py` separates `inference_statistics` from offline `evaluation_metrics`. |
| **Large CSV Chunked Processing** | **Partial** | `prediction_service.py` reads CSVs in 2,000-row chunks, **but currently caps scanning at 25,000 rows by default** (`scan_limit`) and runs synchronously inside the POST request. |
| **Full Flow Persistence & Progress Schema** | **Partial** | `db/models.py`, `db/session.py`, and `db/repository.py` now include progress columns (`status`, `total_rows`, `processed_rows`, `failed_rows`, `error_message`), deduplicated `ON CONFLICT DO NOTHING` batch inserts, `mark_interrupted_analyses_db`, and query indexes. However, `prediction_service.py` still buffers up to **1,000 flows** in RAM and does not yet execute as a background job. |
| **Flow Pagination, Search & Filtering** | **Partial** | Repository (`get_flow_predictions_db`) supports category, attack type, protocol, confidence range, multi-column `ILIKE` search, and validated sorting. API route `GET /api/v1/predictions/{analysis_id}/flows` currently exposes only `skip`, `limit`, and `category`. |
| **Dashboard Analytics** | **Partial** | Reads persisted `analyses` / `flow_predictions` via `analytics_service.py`. `analytics_service.py` still returns `model_usage_counts={}`, while `repository.py` already implements `get_model_usage_counts_db` and non-mock filtering (not yet wired together). |
| **Threat Investigation & Traffic Analysis UI** | **Partial** | `TrafficAnalysis.jsx` uses server-side pagination/category filtering for `/flows`, but search is client-side on the current page. `ThreatDetection.jsx` reads only the first 50 inline flows from `GET /api/v1/predictions/{analysis_id}`. |
| **Offline ML Pipeline (`ml/`)** | **Partial** | `ml/scripts/evaluate.py` works with the saved `storage/ml_models/IoT_Sentinel_MLP_v1.0` bundle. Legacy scripts (`ml/scripts/train.py`, `ml/scripts/predict.py`, `ml/inference/predictor.py`) expect `checkpoint` dicts and `label_encoder.json` not produced by `train_pipeline.py`. |

---

## 3. System Architecture & End-to-End Workflow

### Component Architecture

```mermaid
flowchart TB
    subgraph Client["React 18 + Vite Frontend (frontend/)"]
        UI["Pages: Overview, UploadDataset, TrafficAnalysis, ThreatDetection, ModelPerformance, Reports"]
        Services["Axios API Client (src/services/*)"]
        UI --> Services
    end

    subgraph Proxy["Reverse Proxy (infrastructure/nginx/nginx.conf)"]
        Nginx["Nginx :80 (/ -> frontend:3000, /api/ -> backend:8000)"]
    end

    subgraph Backend["FastAPI Backend (backend/app/)"]
        Routes["API Routes: health, datasets, models, predictions, analytics, reports"]
        Svc["Service Layer: dataset, model, prediction, analytics, report services"]
        ML["ML Runtime (app/ml/): ModelLoader, PyTorchPredictor, IoTFlowMLP, IoTFlowAutoencoder"]
        Repo["Repository & ORM (app/db/): models.py, session.py, repository.py"]
        Routes --> Svc
        Svc --> ML
        Svc --> Repo
    end

    subgraph Storage["Storage & Artifacts"]
        SQLite[("SQLite DB (backend/storage/app.db)")]
        Uploads[("CSV Storage (storage/uploads & data/)")]
        Artifacts[("Model Bundle (storage/ml_models/IoT_Sentinel_MLP_v1.0)")]
        MetricsJSON[("Offline Eval JSON (ml/experiments/metrics/evaluation_metrics.json)")]
    end

    subgraph Research["Offline ML Pipeline (ml/)"]
        Train["ml/scripts/train_pipeline.py"]
        Eval["ml/scripts/evaluate.py"]
        Train --> Artifacts
        Eval --> Artifacts
        Eval --> MetricsJSON
    end

    Services -->|HTTP /api/v1| Routes
    Client -.->|Docker Proxy| Nginx
    Nginx --> Routes
    Repo --> SQLite
    Svc --> Uploads
    ML --> Artifacts
    ML -.->|Loads if present| MetricsJSON
```

### End-to-End Data & Inference Workflow

1. **Dataset Upload or Local Registration**
   - Browser uploads a CSV via `POST /api/v1/datasets/upload` (1 MB chunked write to `UPLOAD_FOLDER`), or local datasets (`train.csv`, `validation.csv`, `test.csv`, `test_sample.csv`) are auto-registered on startup or via `POST /api/v1/datasets/register-local`.
2. **CSV Validation & Metadata Extraction**
   - `dataset_service.validate_csv_file` checks non-empty file and parses the first 50 rows with Pandas; `get_dataset_metadata` inspects up to 10,000 rows for column names and missing counts and counts total lines in 1 MB binary chunks.
3. **Inference Initiation**
   - `POST /api/v1/predictions/analyze` accepts `{ dataset_id, max_rows }` and invokes `analyze_dataset_for_predictions` synchronously (default `scan_limit = 25000` if `max_rows` is omitted).
4. **Preprocessing (`PyTorchPredictor.extract_features`)**
   - Validates that all 46 required feature columns exist and are numeric.
   - Reorders columns to match `metadata.json["feature_columns"]`.
   - Replaces `±inf` with `NaN`, imputes missing values using `scaler.mean_`, and applies `StandardScaler.transform()`.
5. **Model Inference & Open-Set Rejection (`PyTorchPredictor.predict`)**
   - Runs `IoTFlowMLP` to obtain softmax probabilities and top-1 predicted class + confidence.
   - Runs `IoTFlowAutoencoder` to compute per-flow MSE reconstruction error.
   - Flags `potential_unknown_attack` if confidence `< 0.5135` (any class) OR if predicted class is `BenignTraffic` and reconstruction error `> 2.9531`.
6. **Persistence**
   - Writes summary counts to `analyses` and up to the first 1,000 flow records to `flow_predictions` in `backend/storage/app.db`. *(Note: Repository methods for idempotent conflict-safe batching and progress tracking are implemented in `repository.py`, awaiting wiring in `prediction_service.py`.)*
7. **Analytics, Reporting & Investigation**
   - `/analytics/*` aggregates `analyses.prediction_summary`.
   - `/reports/{analysis_id}` returns dataset summary, model metadata, unlabeled `inference_statistics`, and `evaluation_metrics` (populated only if offline evaluation JSON exists).
   - `/traffic` paginates `/api/v1/predictions/{id}/flows`; `/threats` inspects the first 50 inline flows from `/api/v1/predictions/{id}`.

---

## 4. Machine Learning Methodology

All architecture dimensions, hyperparameters, feature columns, and threshold values below are verified from [architectures.py](backend/app/ml/architectures.py), [predictor.py](backend/app/ml/predictor.py), [train_pipeline.py](ml/scripts/train_pipeline.py), [evaluate.py](ml/scripts/evaluate.py), and [metadata.json](storage/ml_models/IoT_Sentinel_MLP_v1.0/metadata.json).

### Model Architectures (Verified from Saved Artifacts & Source)

1. **Known-Class Classifier (`IoTFlowMLP`)**
   - **Input dimension:** `46` numeric flow features.
   - **Hidden layers:** `[128, 64, 32]`, each using `Linear -> BatchNorm1d -> ReLU -> Dropout(0.2)`.
   - **Output layer:** `Linear(32, 31)` raw logits over 31 known classes (`BenignTraffic` at index `0` + 30 known attack classes).
   - **Training (`train_pipeline.py`):** `CrossEntropyLoss`, `Adam(lr=0.001, weight_decay=1e-4)`, `batch_size=256`, `epochs=10`, trained on a sample of the first `150,000` rows of `data/train.csv` (excluding held-out classes) and validated on the first `30,000` rows of `data/validation.csv`.

2. **Benign-Manifold Anomaly Scorer (`IoTFlowAutoencoder`)**
   - **Encoder:** `46 -> 64 (ReLU) -> 32 (ReLU) -> 16 (latent_dim)`.
   - **Decoder:** `16 -> 32 (ReLU) -> 64 (ReLU) -> 46`.
   - **Loss & Training Scope:** `MSELoss`, `Adam(lr=0.001)`, trained **strictly on `BenignTraffic` rows** from the training split.
   - **Scoring:** Per-sample Mean Squared Error (`torch.mean((x - reconstructed) ** 2, dim=1)`).

### Exact 46-Feature Input Schema

Inference enforces the exact training column order stored in `metadata.json`:

```text
flow_duration, Header_Length, Protocol Type, Duration, Rate, Srate, Drate,
fin_flag_number, syn_flag_number, rst_flag_number, psh_flag_number, ack_flag_number,
ece_flag_number, cwr_flag_number, ack_count, syn_count, fin_count, urg_count, rst_count,
HTTP, HTTPS, DNS, Telnet, SMTP, SSH, IRC, TCP, UDP, DHCP, ARP, ICMP, IPv, LLC,
Tot sum, Min, Max, AVG, Std, Tot size, IAT, Number, Magnitue, Radius, Covariance, Variance, Weight
```

*(Note: `"Magnitue"` preserves the original CIC-IoT-2023 column spelling.)*

### Preprocessing Parity

- **Training (`train_pipeline.py`):** Replaces `±inf` with `NaN`, drops incomplete rows, and fits `sklearn.preprocessing.StandardScaler` solely on known training rows.
- **Inference (`PyTorchPredictor.extract_features`):** Requires all 46 columns and numeric dtypes (raises `ValueError` otherwise). Replaces `±inf` with `NaN` and imputes missing cells using `self.scaler.mean_` so missing values map to `0.0` in standardized space rather than raw-zero spikes. Fails loudly (`RuntimeError`) if the scaler is missing or fails to transform.

### Open-Set Rejection Policy

Saved policy in `metadata.json` / `artifacts/metadata/rejection_policy.json`:
- **Confidence threshold:** `0.5135318875312805` (calibrated at the 5th percentile of known validation softmax confidences).
- **Reconstruction threshold:** `2.953054380416872` (calibrated at the 95th percentile of `BenignTraffic` validation MSE).
- **Inference Decision Rules:**
  1. If `use_confidence_rejection` and `max_softmax_prob < confidence_threshold` → reject as `potential_unknown` (`potential_unknown_attack`).
  2. Else if `use_autoencoder_rejection` and `predicted_label == BenignTraffic` and `reconstruction_error > reconstruction_threshold` → reject as `potential_unknown` (`potential_unknown_attack`).
  3. Otherwise → accept as `Normal` (`BenignTraffic`) or `Known Attack` (predicted class label).

> **Design Rationale:** Because the autoencoder is trained only on `BenignTraffic`, known attacks naturally exhibit high benign reconstruction error. Restricting autoencoder rejection to `BenignTraffic` predictions prevents known attacks with high MLP confidence from being misclassified as unknown.

### Training vs. Inference vs. Evaluation Distinction

| Stage | Script / Module | Ground-Truth Labels | Output |
|---|---|---|---|
| **Training** | `ml/scripts/train_pipeline.py` | Required (`label`) | Saves `model.pt`, `autoencoder.pt`, `scaler.joblib`, `preprocessor.pkl`, `metadata.json`. |
| **Runtime Inference** | `backend/app/ml/predictor.py` | Not required (ignored if present) | Per-flow predictions, confidence, AE MSE, rejection reason, and unlabeled counts. |
| **Offline Evaluation** | `ml/scripts/evaluate.py` | Required (`label`) | Computes known-class accuracy, macro/weighted F1, precision, recall, confusion matrix, benign FPR, and held-out unseen detection rate in `ml/experiments/metrics/evaluation_metrics.json`. |

### Current Open-Set Methodology Limitations

- **No OpenMax / EVT:** Thresholding uses softmax max-probability and benign-only AE MSE—not Extreme Value Theory or Weibull activation distance fitting.
- **Unverified Test-Set Metrics:** `metadata.json` records `validation_accuracy = 0.7874` from the 150k-row training run, and `ml/scripts/evaluate.py` has not yet been executed on `data/test.csv`. No macro-F1, precision, recall, FPR, or unseen detection rate is claimed until `evaluate.py` runs.
- **Training Sample Scope:** Existing artifacts were trained on the first 150,000 rows (`nrows=150000`) of `data/train.csv` rather than a stratified full-dataset pass.

---

## 5. Dataset Documentation

Based on [data/reports/dataset_audit.json](data/reports/dataset_audit.json) and [data/reports/schema_report.json](data/reports/schema_report.json) generated by [audit_dataset.py](audit_dataset.py) and [inspect_dataset.py](inspect_dataset.py):

- **Intended Dataset Source:** **CIC-IoT-2023** (Canadian Institute for Cybersecurity, University of New Brunswick — <https://www.unb.ca/cic/datasets/iotdataset-2023.html>).
- **CSV Files Present in `data/`:**

| File | Rows | Columns | Notes |
|---|---:|---:|---|
| `data/train.csv` | 5,491,971 | 47 | 46 float64 features + `label` (object); 0 missing/NaN/Inf cells per audit. |
| `data/validation.csv` | 1,176,851 | 47 | 46 float64 features + `label` (object); 0 missing/NaN/Inf cells per audit. |
| `data/test.csv` | 1,176,851 | 47 | 46 float64 features + `label` (object); 0 missing/NaN/Inf cells per audit. |
| `data/test_sample.csv` | ~1.48 MB | 47 | Lightweight subset also copied in `storage/uploads/` and `backend/storage/uploads/` for local testing. |

- **Label Distribution & Open-Set Split:**
  - `dataset_audit.json` lists **34 distinct `label` classes** across `train.csv`, `validation.csv`, and `test.csv`.
  - **31 Known Classes** (indices `0..30` in `metadata.json`): `BenignTraffic`, `Backdoor_Malware`, `BrowserHijacking`, `CommandInjection`, `DDoS-ACK_Fragmentation`, `DDoS-HTTP_Flood`, `DDoS-ICMP_Fragmentation`, `DDoS-PSHACK_Flood`, `DDoS-RSTFINFlood`, `DDoS-SYN_Flood`, `DDoS-SlowLoris`, `DDoS-SynonymousIP_Flood`, `DDoS-TCP_Flood`, `DDoS-UDP_Flood`, `DDoS-UDP_Fragmentation`, `DNS_Spoofing`, `DictionaryBruteForce`, `DoS-HTTP_Flood`, `DoS-SYN_Flood`, `DoS-TCP_Flood`, `DoS-UDP_Flood`, `MITM-ArpSpoofing`, `Mirai-greip_flood`, `Mirai-udpplain`, `Recon-HostDiscovery`, `Recon-OSScan`, `Recon-PingSweep`, `Recon-PortScan`, `SqlInjection`, `Uploading_Attack`, `XSS`.
  - **3 Held-Out Attack Classes** (present in `validation.csv` and `test.csv`, excluded from `IoTFlowMLP` training): `DDoS-ICMP_Flood`, `Mirai-greeth_flood`, `VulnerabilityScan`.
- **Known Dataset Limitations:**
  - Strong class imbalance (e.g., `DDoS-ICMP_Flood` has 848,088 rows in `train.csv`, whereas `Uploading_Attack` has 140 rows).
  - Constant feature candidates flagged by `dataset_audit.json`: `IRC`, `Telnet` (and `SMTP` in `validation.csv`/`test.csv`).
  - `metadata.json` lists both `"VulnerabilityScan"` and `"Vulnerability_Scan"` under `held_out_attacks`; only `"VulnerabilityScan"` appears in the audited CSVs.
  - Root scripts `audit_dataset.py` and `inspect_dataset.py` contain hardcoded developer paths and require path updates before re-running.

---

## 6. Technology Stack

Verified directly from [frontend/package.json](frontend/package.json), [backend/requirements.txt](backend/requirements.txt), [ml/requirements.txt](ml/requirements.txt), and [infrastructure/compose.yaml](infrastructure/compose.yaml):

| Layer | Technologies & Exact Manifest Dependencies |
|---|---|
| **Frontend** | React `18.3.1`, React Router DOM `6.28.2`, Vite `6.1.0`, Tailwind CSS `3.4.17`, PostCSS `8.5.1`, Autoprefixer `10.4.20`, Axios `1.7.9`, Recharts `2.15.1`, Lucide React `0.475.0`, `clsx` `2.1.1`, `tailwind-merge` `2.6.0` |
| **Backend** | Python 3.11/3.12 (target per `backend/README.md` & `Dockerfile.backend`), FastAPI `0.111.0`, Uvicorn `0.29.0`, Pydantic `2.7.4`, Pydantic Settings `2.3.4`, `python-multipart` `0.0.9` |
| **Machine Learning** | PyTorch `2.3.1+cpu` (backend) / `>=2.0.0` (ML), scikit-learn `1.5.0` / `>=1.3.0`, pandas `2.2.2` / `>=2.0.0`, NumPy `1.26.4` / `>=1.24.0`, joblib `1.4.2` / `>=1.3.0`, PyYAML `>=6.0`, Matplotlib `>=3.7.0`, Seaborn `>=0.12.0` |
| **Database** | SQLite (file-backed with WAL mode & `PRAGMA foreign_keys = ON`), SQLAlchemy `2.0.31` (Async), `aiosqlite` `0.20.0` |
| **Infrastructure & Deployment** | Docker, Docker Compose v2, `python:3.11-slim`, `node:20-alpine`, `nginx:alpine` |
| **Testing & Development** | `pytest` `8.2.2`, `pytest-asyncio` `0.23.7`, `httpx` `0.27.0` |

---

## 7. Repository Structure

```text
sentinelai/
├── README.md                              # Primary project documentation (this file)
├── audit_dataset.py                       # Standalone dataset audit script (uses local path)
├── inspect_dataset.py                     # Standalone CSV schema inspector (uses local path)
├── artifacts/                             # Synced ML checkpoints, scaler & metadata
│   ├── checkpoints/                       # mlp_classifier.pt, autoencoder.pt
│   ├── metadata/                          # rejection_policy.json, training_metadata.json
│   └── preprocessors/                     # scaler.joblib
├── backend/                               # FastAPI application & API test suite
│   ├── README.md                          # Backend module guide
│   ├── .env.example                       # Backend environment template
│   ├── requirements.txt                   # Pinned backend Python dependencies
│   ├── app/
│   │   ├── main.py                        # FastAPI app, CORS, lifespan startup/shutdown
│   │   ├── api/                           # Router & route modules (health, datasets, models, predictions, analytics, reports)
│   │   ├── core/                          # Settings, logging, custom exceptions
│   │   ├── db/                            # SQLAlchemy models, async session/WAL/migrations, repository queries
│   │   ├── ml/                            # PyTorch architectures, ModelLoader, PyTorchPredictor
│   │   ├── schemas/                       # Pydantic request/response contracts
│   │   └── services/                      # Business logic for datasets, models, predictions, analytics, reports
│   ├── storage/
│   │   ├── app.db                         # Local SQLite database
│   │   ├── ml_models/IoT_Sentinel_MLP_v1.0/ # Runtime copy of trained bundle
│   │   └── uploads/                       # test_sample.csv & uploaded CSV storage
│   └── tests/                             # pytest suite (mock API tests + test_phase1_ml.py)
├── data/                                  # CIC-IoT-2023 CSV splits & JSON audit reports
│   └── reports/                           # dataset_audit.json, schema_report.json
├── frontend/                              # React + Vite operational dashboard
│   ├── .env                               # Active frontend env (VITE_DEMO_MODE=false)
│   ├── .env.example                       # Frontend env template
│   ├── package.json                       # Frontend dependencies & scripts
│   ├── vite.config.js                     # Vite config (dev port 3000)
│   └── src/
│       ├── App.jsx                        # React Router routes
│       ├── components/                    # Dashboard charts, dataset dropzone, layout, UI primitives
│       ├── hooks/                         # useApi, useBackendHealth
│       ├── mocks/                         # demoData.js (used only when VITE_DEMO_MODE=true)
│       ├── pages/                         # Overview, TrafficAnalysis, UploadDataset, ThreatDetection, ModelPerformance, Reports, NotFound
│       ├── services/                      # Axios clients for each API domain
│       └── utils/                         # Constants, CSV header preview validation, formatters
├── infrastructure/                        # Docker, Compose, Nginx & bash/python ops scripts
│   ├── README.md                          # Infrastructure guide
│   ├── compose.yaml                       # Multi-container backend, frontend, nginx definition
│   ├── .env.example                       # Compose environment template
│   ├── .dockerignore                      # Docker ignore rules (located inside infrastructure/)
│   ├── docker/                            # Dockerfile.backend, Dockerfile.frontend
│   ├── nginx/nginx.conf                   # Reverse proxy configuration
│   └── scripts/                           # up.sh, down.sh, logs.sh, health-check.sh, clean-generated.sh, verify-structure.py
├── ml/                                    # ML training, evaluation & unit tests
│   ├── README.md                          # ML pipeline guide
│   ├── requirements.txt                   # ML Python dependencies
│   ├── configs/                           # default.yaml, training.yaml, evaluation.yaml
│   ├── data_pipeline/                     # Loading, validation, cleaning, splitting, encoding, scaling
│   ├── evaluation/                        # Metrics, confusion matrix plotting, JSON report generator
│   ├── experiments/metrics/               # Target directory for evaluation_metrics.json
│   ├── inference/                         # Offline scoring & UnknownAttackRejectionPolicy
│   ├── models/                            # IoTFlowMLP, IoTFlowAutoencoder, BaselineRandomForest
│   ├── scripts/                           # train_pipeline.py, evaluate.py, prepare_data.py, train.py, predict.py
│   ├── tests/                             # Unit tests for validation, splitting, models, rejection, metrics
│   └── training/                          # Early stopping, checkpoints, training loops
├── scripts/
│   └── verify_integration.py              # Direct Python service-layer integration check
└── storage/
    ├── ml_models/IoT_Sentinel_MLP_v1.0/   # Primary model artifact bundle
    └── uploads/                           # Local upload/sample CSV directory
```

---

## 8. Installation & Local Setup

### Prerequisites

- **Python:** 3.11 or 3.12 recommended (`backend/requirements.txt` pins `torch==2.3.1+cpu`, `pydantic==2.7.4`, `numpy==1.26.4`).
- **Node.js:** 20.x LTS recommended (`infrastructure/docker/Dockerfile.frontend` uses `node:20-alpine`) with `npm`.

### 1. Backend Setup (Windows PowerShell)

Run commands from the **repository root** (`sentinelai/`) so relative default paths (`backend/storage/app.db`, `storage/ml_models`, `data/`) resolve consistently:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

*(General macOS / Linux equivalent: `python3 -m venv .venv && source .venv/bin/activate && pip install -r backend/requirements.txt`)*

### 2. Environment Configuration

- **Backend:** Default settings in [config.py](backend/app/core/config.py) enable real PyTorch inference (`MOCK_INFERENCE_MODE = False`) and load artifacts from `storage/ml_models`. If you copy `backend/.env.example` to `.env`, review its values carefully—`backend/.env.example` sets `MOCK_INFERENCE_MODE=true` and `MAX_UPLOAD_SIZE_MB=100` by default.
  - **Real ML inference mode (`MOCK_INFERENCE_MODE=false`):** Loads `IoTFlowMLP`, `IoTFlowAutoencoder`, `StandardScaler`, and `metadata.json` from `MODEL_ARTIFACTS_DIR`. If loading fails, `MockPredictor` is **not** activated and `/api/v1/predictions/analyze` returns HTTP `503`.
  - **Mock mode (`MOCK_INFERENCE_MODE=true`):** Uses deterministic `MockPredictor` (cycling Benign / DDoS-SYN_Flood / potential_unknown) without requiring `.pt` checkpoints.
- **Frontend:** [frontend/.env](frontend/.env) currently configures:
  ```env
  VITE_API_BASE_URL=http://127.0.0.1:8000
  VITE_DEMO_MODE=false
  ```

### 3. Database & Model Artifacts

- **Database initialization:** FastAPI's `lifespan` automatically runs `create_tables()` on startup, creating missing tables, applying idempotent SQLite schema migrations, and configuring `PRAGMA foreign_keys = ON` and `PRAGMA journal_mode = WAL`.
- **Model artifacts:** Pre-trained artifacts are already present in `storage/ml_models/IoT_Sentinel_MLP_v1.0/` and `backend/storage/ml_models/IoT_Sentinel_MLP_v1.0/`.

### 4. Start Backend & Frontend

**Terminal 1 — Backend (from repo root):**
```powershell
uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000 --reload
```
*(Or `python -m uvicorn app.main:app --app-dir backend --port 8000`. Note: running `uvicorn` from inside `backend/` changes the working directory so `./backend/storage/app.db` creates a nested `backend/backend/storage/app.db` unless `DATABASE_URL` is overridden.)*

**Terminal 2 — Frontend:**
```powershell
cd frontend
npm install
npm run dev
```
- Frontend dev server: `http://localhost:3000` (configured in [vite.config.js](frontend/vite.config.js))
- Backend API: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`

---

## 9. Configuration Reference

Resolved directly against [backend/app/core/config.py](backend/app/core/config.py), [backend/.env.example](backend/.env.example), [frontend/src/utils/constants.js](frontend/src/utils/constants.js), [frontend/.env](frontend/.env), and [infrastructure/compose.yaml](infrastructure/compose.yaml):

| Variable | Component | Purpose | Default in Code / Active Config | `.env.example` / Compose Value | Required |
|---|---|---|---|---|---|
| `APP_NAME` | Backend | FastAPI application title | `"IoT Sentinel AI"` | `"IoT Sentinel AI"` | Optional |
| `APP_VERSION` | Backend | API version string | `"1.0.0"` | `"1.0.0"` | Optional |
| `API_PREFIX` | Backend | REST API base prefix | `"/api/v1"` | `"/api/v1"` | Optional |
| `DATABASE_URL` | Backend | SQLAlchemy async DB connection string | `"sqlite+aiosqlite:///./backend/storage/app.db"` | Compose: `sqlite+aiosqlite:////app/data/sentinel.db` | Optional |
| `UPLOAD_FOLDER` | Backend | Directory for uploaded CSVs | `"storage/uploads"` | `"storage/uploads"` | Optional |
| `MAX_UPLOAD_SIZE_MB` | Backend | Upload size limit in MB | `500` | `backend/.env.example`: `100` | Optional |
| `CORS_ALLOWED_ORIGINS` | Backend | Allowed CORS origins (JSON list) | `localhost:3000,5173,80`, `127.0.0.1:3000,5173`, `frontend:3000` | `backend/.env.example`: `5173` only | Optional |
| `DATA_DIR` | Backend | Local dataset directory | `"data"` | Compose: `"/app/dataset_source"` | Optional |
| `MOCK_INFERENCE_MODE` | Backend | Toggle real PyTorch vs `MockPredictor` | `False` | `backend/.env.example`: `true` / Compose: `False` | Optional |
| `MODEL_ARTIFACTS_DIR` | Backend | Root folder containing model bundles | `"storage/ml_models"` | `"storage/ml_models"` | Optional |
| `LOGGING_LEVEL` | Backend | Python logging verbosity | `"INFO"` | `"INFO"` | Optional |
| `VITE_API_BASE_URL` | Frontend | Backend API origin fallback | `http://127.0.0.1:8000` (`constants.js`) | `frontend/.env`: `http://127.0.0.1:8000` | Optional |
| `VITE_API_URL` | Frontend | Primary backend API URL override | Checked before `VITE_API_BASE_URL` | Compose: `http://localhost:8000` | Optional |
| `VITE_DEMO_MODE` | Frontend | Serve `demoData.js` instead of API | `false` (`frontend/.env`) | `frontend/.env.example`: `true` | Optional |

> **Configuration Discrepancies to Note:** `infrastructure/.env.example` and `compose.yaml` also define `REJECT_THRESHOLD`, `ENTROPY_CUTOFF`, `EMBEDDING_DIM`, `MODEL_PATH`, `LOG_LEVEL`, `ENVIRONMENT`, and `SECRET_KEY`. None of these are read by `backend/app/core/config.py` (`extra="ignore"`). Rejection thresholds are read from the model bundle's `metadata.json`.

---

## 10. API Documentation

Base URL: `http://127.0.0.1:8000` — Swagger UI (`GET /docs`) and OpenAPI schema (`GET /openapi.json`) are enabled by default in FastAPI.

### Health

| Method | Endpoint | Purpose | Response & Status |
|---|---|---|---|
| `GET` | `/` | Redirects to `/docs` | `307 Redirect` |
| `GET` | `/health` | Root health check | `200`: `status` (`ok`/`error`), `database_available`, `mock_inference_mode`, `ml_model_loaded`, `ml_model_status`, `ml_model_error` |
| `GET` | `/api/v1/health` | Versioned health check (trailing slash also accepted) | Same payload as `/health` |

### Datasets (`/api/v1/datasets`)

| Method | Endpoint | Purpose | Parameters / Body | Behavior & Errors |
|---|---|---|---|---|
| `POST` | `/api/v1/datasets/upload` | Upload & validate CSV | `multipart/form-data` (`file`) | Streams in 1 MB chunks, validates first 50 rows, saves `{uuid}_{filename}`. `400` empty/invalid CSV; `500` on error *(note: `413` is currently caught by outer `except Exception` and returned as `500`)*. |
| `POST` | `/api/v1/datasets/register-local` | Register existing local CSV | `{ filename, split_name }` | Restricts to `test_sample.csv`, `test.csv`, `validation.csv`, `train.csv`. `400` if disallowed/missing. |
| `GET` | `/api/v1/datasets/` | List datasets | `skip=0`, `limit=10` | Returns `PaginatedResponse[DatasetInfo]` *(note: `total` currently equals `len(items)` on page)*. |
| `GET` | `/api/v1/datasets/{dataset_id}` | Get dataset metadata | Path: `dataset_id` | Returns `DatasetInfo`; `400` if not found. |
| `DELETE` | `/api/v1/datasets/{dataset_id}` | Delete dataset & file | Path: `dataset_id` | Returns `204 No Content`; `400` if not found. |

### Models (`/api/v1/models`)

| Method | Endpoint | Purpose | Parameters | Response & Behavior |
|---|---|---|---|---|
| `GET` | `/api/v1/models/` | List models & status | — | Returns `List[ModelInfo]` with runtime status (`Active`, `Error`, `Registered (Not Loaded)`, `Mock Mode`), `loading_error`, and real `metrics`/`confusion_matrix` (`null` if not evaluated). Hides `mock-*` DB rows when `MOCK_INFERENCE_MODE=false`. |
| `GET` | `/api/v1/models/{model_id}` | Get single model details | Path: `model_id` | Returns `ModelInfo`; `404` if not found. |

### Predictions & Flows (`/api/v1/predictions`)

| Method | Endpoint | Purpose | Parameters / Body | Response & Behavior |
|---|---|---|---|---|
| `POST` | `/api/v1/predictions/analyze` | Run inference on dataset | `{ dataset_id, max_rows? }` | Synchronous chunked inference (defaults `max_rows` to `25,000` if omitted; persists first `1,000` flows). Returns `{ analysis_id, message }`. `400` missing dataset or incompatible CSV schema; `503` if real ML model failed to load. |
| `GET` | `/api/v1/predictions/{analysis_id}` | Get analysis summary & inline flows | Path: `analysis_id` | Returns `dataset_summary`, `model_info`, `prediction_summary`, `timestamp`, and first `50` persisted flows in `predictions`. `400` if not found. |
| `GET` | `/api/v1/predictions/{analysis_id}/flows` | Paginated flow predictions | `skip=0`, `limit=50` (`1..500`), `category?` | Filters by `category` (`normal`, `known_attack`, `potential_unknown_attack`). Returns `FlowPredictionListResponse`. |

### Analytics & Reports (`/api/v1/analytics`, `/api/v1/reports`)

| Method | Endpoint | Purpose | Parameters | Response & Behavior |
|---|---|---|---|---|
| `GET` | `/api/v1/analytics/overview` | Aggregate overview counts | — | Returns `total_analyses`, `normal_count`, `known_attack_count`, `potential_unknown_count`, `model_usage_counts` *(currently `{}` in `analytics_service.py`)*. |
| `GET` | `/api/v1/analytics/attacks` | Known attack breakdown | — | Returns `total_known_attacks` and sorted `distributions` (`attack_type`, `count`, `percentage`). |
| `GET` | `/api/v1/analytics/history` | Recent analysis runs | `limit=10` | Returns `analyses` and `total` *(reflects returned slice length)*. |
| `GET` | `/api/v1/reports/{analysis_id}` | Structured analysis report | Path: `analysis_id` | Returns `dataset_summary`, `model_metadata`, `prediction_summary`, `inference_statistics`, and `evaluation_metrics` (`unlabeled_inference_only` unless offline evaluation JSON exists). `400` if missing. |

---

## 11. Dashboard & Frontend

Routing is defined in [frontend/src/App.jsx](frontend/src/App.jsx):

| Route | Page Component | Responsibilities & Current Behavior |
|---|---|---|
| `/` | `Overview.jsx` | Displays summary metric cards, `ThreatSummary` alert, `AttackDistributionChart` (known attacks only), `DetectionTrendChart` (collapses history by weekday name), and `RecentAnalysesTable` (links to `/traffic?id=...`). |
| `/datasets/upload` | `UploadDataset.jsx` | Client-side header/500 KB preview (`csvValidation.js`), `CsvDropzone` (500 MB limit), upload progress bar, and redirect to `/traffic`. |
| `/traffic` | `TrafficAnalysis.jsx` | Dataset selector, synchronous inference trigger, `AnalysisSummary`, category filter (`ALL`/`REJECTED`/`KNOWN`/`NORMAL`), server-side paginated table (`10`/`50`/`100` per page) via `/flows`, and flow-detail modal. *Search input filters only the currently fetched page.* |
| `/threats` | `ThreatDetection.jsx` | Selects from recent analyses, filters flows by category/search, inspects flow modal, and exports up to 500 matching flows via `/flows` to CSV. *Table reads only the first 50 inline flows from `/predictions/{id}`.* |
| `/models` | `ModelPerformance.jsx` | Renders loaded/registered models, `loading_error` banner if failed, genuine offline metrics + confusion matrix when present, or explicit `"Offline test-set evaluation metrics not yet generated"` notice with recorded training validation accuracy. |
| `/reports` | `Reports.jsx` | Lists analyses from `/analytics/history` and downloads full JSON reports from `/api/v1/reports/{analysis_id}`. |
| `*` | `NotFound.jsx` | 404 fallback page. |

---

## 12. Testing & Offline Evaluation

### Test Suites & Commands

- **Backend Tests (`backend/tests/`):**
  - Covers health (`test_health.py`), dataset upload/CRUD (`test_datasets.py`), mock prediction API (`test_predictions.py`), analytics (`test_analytics.py`), reports (`test_reports.py`), and Phase 1 real-model preprocessing/rejection/no-fallback unit tests (`test_phase1_ml.py`).
  - Note: `backend/tests/conftest.py` enables `MOCK_INFERENCE_MODE = True` globally for API fixture tests; `test_upload_large_file_exceeding_limit` is a placeholder (`pass`).
  - Command (from repo root with backend venv active):
    ```powershell
    pytest backend/tests -v
    ```
- **ML Unit Tests (`ml/tests/`):**
  - Covers schema validation/cleaning (`test_data_validation.py`), experimental splitting (`test_splitting.py`), model forward passes (`test_models.py`), rejection policy (`test_rejection.py`), and metric computation (`test_metrics.py`) using synthetic fixtures.
  - Command (from repo root):
    ```powershell
    pytest ml/tests -v
    ```
- **Frontend:** `frontend/package.json` provides `npm run build` and `npm run lint`; there is no automated frontend unit or E2E test suite.
- **Service Integration Script:** `python scripts/verify_integration.py` exercises service functions directly against SQLite and `test_sample.csv`.

### Offline Evaluation Script (`ml/scripts/evaluate.py`)

Evaluates the saved `storage/ml_models/IoT_Sentinel_MLP_v1.0` bundle in streaming chunks against a labeled CSV (`data/test.csv` or `data/validation.csv`), computing known-class `accuracy`, `macro_f1`, `weighted_f1`, `precision`, `recall`, `confusion_matrix`, benign `false_positive_rate`, `normal_false_rejection_rate`, `known_attack_false_rejection_rate`, and held-out `unseen_detection_rate` with explicit denominators:

```powershell
python ml/scripts/evaluate.py --model-dir storage/ml_models/IoT_Sentinel_MLP_v1.0 --eval-csv data/test.csv --output-json ml/experiments/metrics/evaluation_metrics.json
```

### Verification Status

> **Unverified at Runtime:** In the current workspace environment, `C:\Python314\python.exe` is missing from disk and `frontend/node_modules` is not installed. Therefore, `pytest backend/tests`, `pytest ml/tests`, `ml/scripts/evaluate.py`, `scripts/verify_integration.py`, and `npm run build` **have not been executed** against the current code and remain unverified at runtime.

---

## 13. Deployment (Docker & Nginx)

Container orchestration is defined in [infrastructure/compose.yaml](infrastructure/compose.yaml):

| Service | Container | Port(s) | Storage / Volumes | Notes |
|---|---|---|---|---|
| `backend` | `iot-sentinel-backend` | `8000:8000` | `sqlite_data:/app/data`, `../storage/ml_models:/app/storage/ml_models:ro`, `../data:/app/dataset_source:ro`, `uploads_data:/app/storage/uploads` | Builds `Dockerfile.backend` (`python:3.11-slim`, PyTorch CPU); runs `uvicorn app.main:app` with `MOCK_INFERENCE_MODE=False`. |
| `frontend` | `iot-sentinel-frontend` | `3000:3000` | — | Builds `Dockerfile.frontend` (`node:20-alpine`), runs `npm run dev` (Vite dev server). |
| `nginx` | `iot-sentinel-proxy` | `80:80` | `./nginx/nginx.conf:ro` | Proxies `/` -> `frontend:3000`, `/api/`, `/docs`, `/openapi.json`, `/health` -> `backend:8000`; `client_max_body_size 500M`, `proxy_read_timeout 300s`. |

Launch from `infrastructure/` (Linux/macOS/WSL): `cd infrastructure/scripts && ./up.sh` (or `docker compose -f infrastructure/compose.yaml up -d --build`).

### Deployment & Production Limitations

- **Development Frontend Container:** `Dockerfile.frontend` runs Vite's dev server (`npm run dev`), not a production static build (`vite build`).
- **`.dockerignore` Placement:** `.dockerignore` is placed inside `infrastructure/.dockerignore` rather than the repository root (`context: ..`), so `docker compose build` does not ignore root `data/` (~2.3 GB) during context transfer.
- **Health Script Mismatch:** `infrastructure/scripts/health-check.sh` checks for `"healthy"` in the `/health` response, whereas `/health` returns `{"status": "ok", ...}`.
- **CORS / Proxy Coupling:** Compose sets `VITE_API_URL=http://localhost:8000`, which works only from the local host browser rather than routing cleanly through Nginx `/api/` on remote hosts.

---

## 14. Limitations & Future Improvements

### Known Current Limitations
- **Processing & Persistence Caps:** `prediction_service.py` still defaults to `25,000` rows max scan (`max_rows=None`) and persists only the first `1,000` flows per analysis, blocking the event loop during inference.
- **Threat Investigation Truncation:** `ThreatDetection.jsx` renders from the first 50 inline flows returned by `GET /api/v1/predictions/{id}` rather than paginating `/flows`.
- **Client-Side Search Only in Traffic Analysis:** Searching in `TrafficAnalysis.jsx` filters only the current page; `GET /api/v1/predictions/{id}/flows` does not yet wire the `search`, `sort_by`, `sort_order`, or `attack_type` parameters already implemented in `repository.py`.
- **Analytics Gaps:** `analytics_service.py` still returns `model_usage_counts={}`; `DetectionTrendChart` aggregates recent runs by weekday name rather than calendar buckets.
- **Historical DB State:** `backend/storage/app.db` retains older seeded/mock rows (`mock-model-v1.0`, `anl-5a09623a`) alongside real inference runs (`anl-2d07bcee`).
- **Upload Edge Cases:** `datasets.py` catches HTTP `413` inside its generic `except Exception` block (returning `500`), uses non-UUID temp filenames during upload streaming, and validates only 50 rows on upload.

### Partially Implemented Capabilities
- `backend/app/db/models.py`, `session.py`, `repository.py`, `schemas/prediction.py`, and `schemas/analytics.py` already include `analyses` progress tracking columns, `mark_interrupted_analyses_db`, `ON CONFLICT DO NOTHING` batch flow persistence, multi-filter/sorted `get_flow_predictions_db`, and `get_model_usage_counts_db`—awaiting wiring in `prediction_service.py`, `predictions.py`, `analytics_service.py`, and the frontend.

### Planned Improvements
1. Wire async background task execution, streaming per-chunk `FlowPrediction` persistence, and live progress polling (`GET /api/v1/predictions/{id}/status`).
2. Expose full server-side search, sorting, and filtering on `/flows` and update `TrafficAnalysis.jsx` and `ThreatDetection.jsx`.
3. Wire `get_model_usage_counts_db` and non-mock filtering in `analytics_service.py`.
4. Fix upload temp-file UUID naming, `413` re-raising, full-file schema validation, and non-blocking I/O.
5. Move `.dockerignore` to repo root, switch `Dockerfile.frontend` to multi-stage static build, fix `health-check.sh`, and run full `pytest` + `ml/scripts/evaluate.py` verification.

---

## 15. Screenshots & Demonstration

No dashboard screenshots or screen recordings currently exist in the repository (`frontend/public/favicon.svg` is the only static graphic asset). Run the backend and frontend locally per [Section 8](#8-installation--local-setup) to inspect the live UI.

---

## 16. License & Acknowledgements

- **License:** No `LICENSE` file is currently present in this repository. All rights reserved by the repository authors unless a license is added.
- **Dataset Attribution:** Feature schema and training/evaluation splits are derived from the **CIC-IoT-2023** dataset published by the **Canadian Institute for Cybersecurity (University of New Brunswick)**.
- **Submodule Guides:** Additional component-specific notes are available in [backend/README.md](backend/README.md), [ml/README.md](ml/README.md), and [infrastructure/README.md](infrastructure/README.md) *(note that those older guides may contain pre-Phase-1 terminology such as mock-by-default or Mahalanobis/entropy references; this root `README.md` is the authoritative reference)*.
