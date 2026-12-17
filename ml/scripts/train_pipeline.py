"""
Dedicated reproducible training script for IoT Sentinel AI.
Uses train.csv and validation.csv to train PyTorch MLP and Autoencoder,
calibrates unknown rejection thresholds on validation.csv,
and exports all required artifacts to storage/ml_models/IoT_Sentinel_MLP_v1.0/
and ml/artifacts/.
"""
import os
import sys
import copy
import json
import time
import joblib
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.preprocessing import StandardScaler

# Ensure root is in path
sys.path.insert(0, os.path.abspath("."))

from ml.models.mlp import IoTFlowMLP
from ml.models.autoencoder import IoTFlowAutoencoder
from ml.inference.scoring import compute_prediction_scores
from ml.inference.unknown_rejection import UnknownAttackRejectionPolicy

HELD_OUT_ATTACKS = [
    "DDoS-ICMP_Flood",
    "Mirai-greeth_flood",
    "VulnerabilityScan",
    "Vulnerability_Scan"
]
NORMAL_LABEL = "BenignTraffic"
TARGET_COL = "label"

def train_and_export_artifacts(
    train_csv_path: str = "data/train.csv",
    val_csv_path: str = "data/validation.csv",
    sample_train_size: int = 150000,
    sample_val_size: int = 30000,
    epochs: int = 10,
    batch_size: int = 256,
    device: str = "cpu"
):
    print(f"=== [1/6] Loading Train & Validation Samples from {train_csv_path} and {val_csv_path} ===")
    
    # Load sample rows directly from train.csv and validation.csv without loading entire multi-GB file into RAM
    df_train = pd.read_csv(train_csv_path, nrows=sample_train_size)
    df_val = pd.read_csv(val_csv_path, nrows=sample_val_size)
    
    print(f"Train raw shape: {df_train.shape}, Val raw shape: {df_val.shape}")
    
    # Drop rows with NaN or infinite values if any
    df_train = df_train.replace([np.inf, -np.inf], np.nan).dropna()
    df_val = df_val.replace([np.inf, -np.inf], np.nan).dropna()

    feature_cols = [c for c in df_train.columns if c != TARGET_COL]
    print(f"Number of features: {len(feature_cols)}")

    print(f"=== [2/6] Preparing Open-Set Label Encodings and Train Splits ===")
    # Exclude held-out attacks from training set
    train_known_mask = ~df_train[TARGET_COL].isin(HELD_OUT_ATTACKS)
    df_train_known = df_train[train_known_mask].copy()

    # Identify distinct known classes
    unique_known_labels = sorted(df_train_known[TARGET_COL].unique())
    if NORMAL_LABEL in unique_known_labels:
        unique_known_labels.remove(NORMAL_LABEL)
        unique_known_labels = [NORMAL_LABEL] + unique_known_labels

    label_to_idx = {lbl: idx for idx, lbl in enumerate(unique_known_labels)}
    idx_to_label = {idx: lbl for idx, lbl in enumerate(unique_known_labels)}
    num_classes = len(unique_known_labels)
    print(f"Known classes count: {num_classes}. Classes: {unique_known_labels}")

    # Prepare features and labels
    X_train_raw = df_train_known[feature_cols].values
    y_train = np.array([label_to_idx[lbl] for lbl in df_train_known[TARGET_COL]])

    # Fit StandardScaler ON TRAINING DATA ONLY
    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train_raw)

    # Validation known
    val_known_mask = ~df_val[TARGET_COL].isin(HELD_OUT_ATTACKS)
    # Also filter only labels seen in training
    val_seen_mask = val_known_mask & df_val[TARGET_COL].isin(unique_known_labels)
    df_val_known = df_val[val_seen_mask].copy()
    X_val = scaler.transform(df_val_known[feature_cols].values)
    y_val = np.array([label_to_idx[lbl] for lbl in df_val_known[TARGET_COL]])

    print(f"Known Train shape: {X_train.shape}, Known Val shape: {X_val.shape}")

    print(f"=== [3/6] Training PyTorch MLP Classifier ({epochs} epochs) ===")
    train_ds = TensorDataset(torch.tensor(X_train, dtype=torch.float32), torch.tensor(y_train, dtype=torch.long))
    val_ds = TensorDataset(torch.tensor(X_val, dtype=torch.float32), torch.tensor(y_val, dtype=torch.long))

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False)

    mlp_model = IoTFlowMLP(
        input_dim=len(feature_cols),
        num_classes=num_classes,
        hidden_dims=[128, 64, 32],
        activation="relu",
        dropout=0.2,
        use_batch_norm=True
    ).to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(mlp_model.parameters(), lr=0.001, weight_decay=1e-4)

    best_val_loss = float("inf")
    best_val_acc = 0.0
    best_mlp_weights = None

    for ep in range(1, epochs + 1):
        mlp_model.train()
        train_loss = 0.0
        for bx, by in train_loader:
            bx, by = bx.to(device), by.to(device)
            optimizer.zero_grad()
            logits = mlp_model(bx)
            loss = criterion(logits, by)
            loss.backward()
            optimizer.step()
            train_loss += loss.item() * len(bx)
        train_loss /= len(X_train)

        mlp_model.eval()
        val_loss = 0.0
        correct = 0
        with torch.no_grad():
            for bx, by in val_loader:
                bx, by = bx.to(device), by.to(device)
                logits = mlp_model(bx)
                val_loss += criterion(logits, by).item() * len(bx)
                preds = torch.argmax(logits, dim=1)
                correct += (preds == by).sum().item()
        val_loss /= len(X_val)
        val_acc = correct / len(X_val)

        print(f"Epoch {ep}/{epochs} - Train Loss: {train_loss:.4f} | Val Loss: {val_loss:.4f} | Val Acc: {val_acc:.4f}")
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            best_val_acc = val_acc
            best_mlp_weights = copy.deepcopy(mlp_model.state_dict())

    if best_mlp_weights:
        mlp_model.load_state_dict(best_mlp_weights)
        val_acc = best_val_acc

    print(f"=== [4/6] Training Autoencoder Anomaly Model on Benign Traffic ===")
    normal_train_mask = (y_train == label_to_idx[NORMAL_LABEL])
    X_train_normal = X_train[normal_train_mask]
    normal_val_mask = (y_val == label_to_idx[NORMAL_LABEL])
    X_val_normal = X_val[normal_val_mask]

    print(f"Normal Train samples: {len(X_train_normal)}, Normal Val samples: {len(X_val_normal)}")

    ae_model = IoTFlowAutoencoder(
        input_dim=len(feature_cols),
        hidden_dims=[64, 32],
        latent_dim=16,
        activation="relu"
    ).to(device)

    ae_loader = DataLoader(TensorDataset(torch.tensor(X_train_normal, dtype=torch.float32)), batch_size=batch_size, shuffle=True)
    ae_val_loader = DataLoader(TensorDataset(torch.tensor(X_val_normal, dtype=torch.float32)), batch_size=batch_size, shuffle=False)

    ae_optimizer = torch.optim.Adam(ae_model.parameters(), lr=0.001)
    ae_criterion = nn.MSELoss()

    for ep in range(1, epochs + 1):
        ae_model.train()
        ae_train_loss = 0.0
        for (bx,) in ae_loader:
            bx = bx.to(device)
            ae_optimizer.zero_grad()
            recon = ae_model(bx)
            loss = ae_criterion(recon, bx)
            loss.backward()
            ae_optimizer.step()
            ae_train_loss += loss.item() * len(bx)
        ae_train_loss /= len(X_train_normal)

        ae_model.eval()
        ae_val_loss = 0.0
        with torch.no_grad():
            for (bx,) in ae_val_loader:
                bx = bx.to(device)
                recon = ae_model(bx)
                ae_val_loss += ae_criterion(recon, bx).item() * len(bx)
        ae_val_loss /= len(X_val_normal)

        print(f"AE Epoch {ep}/{epochs} - Train MSE: {ae_train_loss:.5f} | Val MSE: {ae_val_loss:.5f}")

    print(f"=== [5/6] Tuning Rejection Policy on Validation Data (Leak-Free) ===")
    mlp_model.eval()
    ae_model.eval()
    with torch.no_grad():
        val_tensor = torch.tensor(X_val, dtype=torch.float32).to(device)
        logits = mlp_model(val_tensor)
        probs = torch.softmax(logits, dim=1)
        confidences, _ = torch.max(probs, dim=1)
        confidences = confidences.cpu().numpy()

        recon = ae_model(val_tensor)
        recon_errors = torch.mean((recon - val_tensor) ** 2, dim=1).cpu().numpy()

    # Normal validation samples for reconstruction threshold
    val_normal_indices = np.where(y_val == label_to_idx[NORMAL_LABEL])[0]
    normal_recon_errors = recon_errors[val_normal_indices]

    rejection_policy = UnknownAttackRejectionPolicy(
        use_confidence_rejection=True,
        use_autoencoder_rejection=True
    )
    rejection_policy.tune_thresholds(
        val_confidences=confidences,
        val_recon_errors=normal_recon_errors,
        conf_percentile=5.0,
        recon_percentile=95.0
    )
    print(f"Calibrated Rejection Policy: {rejection_policy.to_dict()}")

    print(f"=== [6/6] Saving Artifacts to Project Directories ===")
    dest_dirs = [
        "storage/ml_models/IoT_Sentinel_MLP_v1.0",
        "backend/storage/ml_models/IoT_Sentinel_MLP_v1.0",
        "artifacts/checkpoints",
        "artifacts/preprocessors",
        "artifacts/metadata"
    ]
    for d in dest_dirs:
        os.makedirs(d, exist_ok=True)

    metadata = {
        "name": "IoT_Sentinel_MLP",
        "version": "1.0",
        "task": "classification",
        "model_type": "PyTorch_MLP_with_Autoencoder_Rejection",
        "feature_columns": feature_cols,
        "input_dim": len(feature_cols),
        "num_classes": num_classes,
        "label_to_idx": label_to_idx,
        "idx_to_label": {str(k): v for k, v in idx_to_label.items()},
        "normal_label": NORMAL_LABEL,
        "held_out_attacks": HELD_OUT_ATTACKS,
        "trained_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "validation_accuracy": float(val_acc),
        "rejection_policy": rejection_policy.to_dict(),
        "hidden_dims": [128, 64, 32]
    }

    # Save to storage/ml_models/IoT_Sentinel_MLP_v1.0
    model_export_dir = "storage/ml_models/IoT_Sentinel_MLP_v1.0"
    torch.save(mlp_model.state_dict(), os.path.join(model_export_dir, "model.pt"))
    torch.save(ae_model.state_dict(), os.path.join(model_export_dir, "autoencoder.pt"))
    joblib.dump(scaler, os.path.join(model_export_dir, "scaler.joblib"))
    with open(os.path.join(model_export_dir, "preprocessor.pkl"), "wb") as f:
        import pickle
        pickle.dump(scaler, f)
    with open(os.path.join(model_export_dir, "metadata.json"), "w") as f:
        json.dump(metadata, f, indent=2)

    # Also sync to backend/storage/ml_models/IoT_Sentinel_MLP_v1.0
    backend_export_dir = "backend/storage/ml_models/IoT_Sentinel_MLP_v1.0"
    torch.save(mlp_model.state_dict(), os.path.join(backend_export_dir, "model.pt"))
    torch.save(ae_model.state_dict(), os.path.join(backend_export_dir, "autoencoder.pt"))
    joblib.dump(scaler, os.path.join(backend_export_dir, "scaler.joblib"))
    with open(os.path.join(backend_export_dir, "preprocessor.pkl"), "wb") as f:
        pickle.dump(scaler, f)
    with open(os.path.join(backend_export_dir, "metadata.json"), "w") as f:
        json.dump(metadata, f, indent=2)

    # Save to artifacts/
    torch.save(mlp_model.state_dict(), "artifacts/checkpoints/mlp_classifier.pt")
    torch.save(ae_model.state_dict(), "artifacts/checkpoints/autoencoder.pt")
    joblib.dump(scaler, "artifacts/preprocessors/scaler.joblib")
    with open("artifacts/metadata/rejection_policy.json", "w") as f:
        json.dump(rejection_policy.to_dict(), f, indent=2)
    with open("artifacts/metadata/training_metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)

    print("=== Training & Artifact Generation Complete! ===")
    return metadata

if __name__ == "__main__":
    train_and_export_artifacts()
