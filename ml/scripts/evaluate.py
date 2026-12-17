"""
Reproducible open-set and closed-set evaluation script for IoT Sentinel AI.

Evaluates the existing saved model bundle (storage/ml_models/IoT_Sentinel_MLP_v1.0)
in streaming chunks directly against labeled validation/test CSVs without copying
datasets or overwriting trained model weights.
"""
import argparse
import os
import sys
import json
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, confusion_matrix

# Ensure repository root is importable
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from ml.models.mlp import IoTFlowMLP
from ml.models.autoencoder import IoTFlowAutoencoder
from ml.inference.unknown_rejection import UnknownAttackRejectionPolicy


def evaluate_saved_bundle(
    model_dir: str,
    eval_csv: str,
    output_json: str,
    chunksize: int = 10000,
    max_rows: Optional[int] = None,
    device: str = "cpu",
) -> Dict[str, Any]:
    if not os.path.isdir(model_dir):
        raise FileNotFoundError(f"Model directory not found: {model_dir}")
    if not os.path.exists(eval_csv):
        raise FileNotFoundError(f"Evaluation CSV not found: {eval_csv}")

    metadata_path = os.path.join(model_dir, "metadata.json")
    with open(metadata_path, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    feature_columns: List[str] = metadata["feature_columns"]
    label_to_idx: Dict[str, int] = metadata["label_to_idx"]
    idx_to_label: Dict[int, str] = {int(k): v for k, v in metadata["idx_to_label"].items()}
    normal_label: str = metadata.get("normal_label", "BenignTraffic")
    normal_idx: int = int(label_to_idx[normal_label])
    held_out_attacks = set(metadata.get("held_out_attacks", []))
    rej_cfg = metadata.get("rejection_policy", {})

    input_dim = int(metadata["input_dim"])
    num_classes = int(metadata["num_classes"])
    hidden_dims = metadata.get("hidden_dims", [128, 64, 32])

    mlp = IoTFlowMLP(
        input_dim=input_dim,
        num_classes=num_classes,
        hidden_dims=hidden_dims,
        dropout=float(metadata.get("dropout") or 0.2),
    ).to(device)
    mlp_state = torch.load(os.path.join(model_dir, "model.pt"), map_location=device, weights_only=True)
    mlp.load_state_dict(mlp_state)
    mlp.eval()

    ae = None
    ae_path = os.path.join(model_dir, "autoencoder.pt")
    if os.path.exists(ae_path):
        ae = IoTFlowAutoencoder(
            input_dim=input_dim,
            hidden_dims=metadata.get("ae_hidden_dims", [64, 32]),
            latent_dim=int(metadata.get("ae_latent_dim", 16)),
        ).to(device)
        ae_state = torch.load(ae_path, map_location=device, weights_only=True)
        ae.load_state_dict(ae_state)
        ae.eval()

    scaler = joblib.load(os.path.join(model_dir, "scaler.joblib"))
    if not hasattr(scaler, "transform"):
        raise RuntimeError("Loaded scaler lacks transform().")

    policy = UnknownAttackRejectionPolicy(
        confidence_threshold=float(rej_cfg.get("confidence_threshold", 0.5135)),
        reconstruction_threshold=float(rej_cfg.get("reconstruction_threshold", 2.9531)),
        use_confidence_rejection=bool(rej_cfg.get("use_confidence_rejection", True)),
        use_autoencoder_rejection=bool(rej_cfg.get("use_autoencoder_rejection", True)),
    )

    known_y_true: List[np.ndarray] = []
    known_y_pred: List[np.ndarray] = []
    known_rejected_chunks: List[np.ndarray] = []
    unknown_rejected_chunks: List[np.ndarray] = []

    rows_scanned = 0
    rows_dropped_nonfinite = 0
    unmapped_labels: Dict[str, int] = {}

    for chunk in pd.read_csv(eval_csv, chunksize=chunksize, low_memory=False):
        if max_rows is not None and rows_scanned >= max_rows:
            break
        if max_rows is not None and rows_scanned + len(chunk) > max_rows:
            chunk = chunk.iloc[: (max_rows - rows_scanned)]
        rows_scanned += len(chunk)

        if "label" not in chunk.columns:
            raise ValueError(f"Evaluation CSV '{eval_csv}' must contain ground-truth 'label' column.")
        missing_cols = [c for c in feature_columns if c not in chunk.columns]
        if missing_cols:
            raise ValueError(f"Evaluation CSV missing required features: {missing_cols[:10]}")

        chunk_clean = chunk.replace([np.inf, -np.inf], np.nan)
        valid_mask = chunk_clean[feature_columns + ["label"]].notna().all(axis=1)
        rows_dropped_nonfinite += int((~valid_mask).sum())
        chunk_clean = chunk_clean[valid_mask]
        if chunk_clean.empty:
            continue

        X_scaled = scaler.transform(chunk_clean[feature_columns].to_numpy(dtype=np.float32)).astype(np.float32)
        with torch.no_grad():
            x_tensor = torch.tensor(X_scaled, dtype=torch.float32, device=device)
            probs = torch.softmax(mlp(x_tensor), dim=1)
            confs, preds = torch.max(probs, dim=1)
            confs_np = confs.cpu().numpy()
            preds_np = preds.cpu().numpy()
            recon_np = ae.compute_reconstruction_error(x_tensor).cpu().numpy() if ae is not None else None

        _, is_rejected, _ = policy.predict_with_rejection(
            known_class_indices=preds_np,
            confidences=confs_np,
            reconstruction_errors=recon_np,
            normal_class_idx=normal_idx,
            apply_ae_to_normal_only=True,
        )

        labels_series = chunk_clean["label"].astype(str)
        known_mask = labels_series.isin(label_to_idx).to_numpy()
        unknown_mask = labels_series.isin(held_out_attacks).to_numpy()
        other_mask = ~(known_mask | unknown_mask)
        if other_mask.any():
            for lbl in labels_series[other_mask]:
                unmapped_labels[lbl] = unmapped_labels.get(lbl, 0) + 1

        if known_mask.any():
            y_k = np.array([label_to_idx[lbl] for lbl in labels_series[known_mask]], dtype=np.int64)
            known_y_true.append(y_k)
            known_y_pred.append(preds_np[known_mask])
            known_rejected_chunks.append(is_rejected[known_mask])

        if unknown_mask.any():
            unknown_rejected_chunks.append(is_rejected[unknown_mask])

    y_k_true = np.concatenate(known_y_true) if known_y_true else np.array([], dtype=np.int64)
    y_k_pred = np.concatenate(known_y_pred) if known_y_pred else np.array([], dtype=np.int64)
    k_rej = np.concatenate(known_rejected_chunks) if known_rejected_chunks else np.array([], dtype=bool)
    u_rej = np.concatenate(unknown_rejected_chunks) if unknown_rejected_chunks else np.array([], dtype=bool)

    label_indices = list(range(num_classes))
    class_names = [idx_to_label[i] for i in label_indices]

    if len(y_k_true) == 0:
        raise RuntimeError("No known-class evaluation samples found.")

    macro_f1 = float(f1_score(y_k_true, y_k_pred, average="macro", zero_division=0))
    weighted_f1 = float(f1_score(y_k_true, y_k_pred, average="weighted", zero_division=0))
    macro_precision = float(precision_score(y_k_true, y_k_pred, average="macro", zero_division=0))
    macro_recall = float(recall_score(y_k_true, y_k_pred, average="macro", zero_division=0))
    known_accuracy = float(accuracy_score(y_k_true, y_k_pred))
    cm = confusion_matrix(y_k_true, y_k_pred, labels=label_indices)

    # Open-set rejection denominators (explicitly defined)
    normal_mask = y_k_true == normal_idx
    known_attack_mask = ~normal_mask

    total_normal = int(np.sum(normal_mask))
    normal_rejected_count = int(np.sum(k_rej[normal_mask])) if total_normal > 0 else 0
    # False positive rate on benign traffic = benign predicted as attack OR falsely rejected
    normal_misclassified_as_attack = int(np.sum((y_k_pred[normal_mask] != normal_idx) & (~k_rej[normal_mask]))) if total_normal > 0 else 0
    benign_false_positive_count = normal_rejected_count + normal_misclassified_as_attack
    false_positive_rate = float(benign_false_positive_count / total_normal) if total_normal > 0 else 0.0
    normal_false_rejection_rate = float(normal_rejected_count / total_normal) if total_normal > 0 else 0.0

    total_known_attacks = int(np.sum(known_attack_mask))
    known_attack_rejected_count = int(np.sum(k_rej[known_attack_mask])) if total_known_attacks > 0 else 0
    known_attack_rejection_rate = float(known_attack_rejected_count / total_known_attacks) if total_known_attacks > 0 else 0.0

    total_unknown = int(len(u_rej))
    unknown_rejected_count = int(np.sum(u_rej))
    unseen_detection_rate = float(unknown_rejected_count / total_unknown) if total_unknown > 0 else 0.0

    report = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "model_name": metadata.get("name"),
        "model_version": metadata.get("version"),
        "eval_csv": eval_csv,
        "rows_scanned": rows_scanned,
        "rows_dropped_nonfinite": rows_dropped_nonfinite,
        "unmapped_labels": unmapped_labels,
        "rejection_policy": {
            **policy.to_dict(),
            "apply_ae_to_normal_only": True,
        },
        "metrics": {
            "accuracy": round(known_accuracy, 6),
            "macro_f1": round(macro_f1, 6),
            "weighted_f1": round(weighted_f1, 6),
            "precision": round(macro_precision, 6),
            "recall": round(macro_recall, 6),
            "false_positive_rate": round(false_positive_rate, 6),
            "normal_false_rejection_rate": round(normal_false_rejection_rate, 6),
            "known_attack_false_rejection_rate": round(known_attack_rejection_rate, 6),
            "unseen_detection_rate": round(unseen_detection_rate, 6),
        },
        "denominators": {
            "total_known_samples": int(len(y_k_true)),
            "total_normal_samples": total_normal,
            "normal_rejected_count": normal_rejected_count,
            "normal_misclassified_as_attack_count": normal_misclassified_as_attack,
            "total_known_attack_samples": total_known_attacks,
            "known_attack_rejected_count": known_attack_rejected_count,
            "total_heldout_unknown_samples": total_unknown,
            "heldout_unknown_rejected_count": unknown_rejected_count,
        },
        "confusion_matrix": {
            "labels": class_names,
            "matrix": cm.tolist(),
        },
    }

    os.makedirs(os.path.dirname(output_json), exist_ok=True)
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    return report


def main():
    parser = argparse.ArgumentParser(description="Evaluate IoT Sentinel AI saved model bundle on labeled CSV")
    parser.add_argument("--model-dir", type=str, default="storage/ml_models/IoT_Sentinel_MLP_v1.0")
    parser.add_argument("--eval-csv", type=str, default="data/test.csv")
    parser.add_argument("--output-json", type=str, default="ml/experiments/metrics/evaluation_metrics.json")
    parser.add_argument("--chunksize", type=int, default=10000)
    parser.add_argument("--max-rows", type=int, default=None)
    parser.add_argument("--device", type=str, default="cpu")
    args = parser.parse_args()

    report = evaluate_saved_bundle(
        model_dir=args.model_dir,
        eval_csv=args.eval_csv,
        output_json=args.output_json,
        chunksize=args.chunksize,
        max_rows=args.max_rows,
        device=args.device,
    )
    print(json.dumps({k: v for k, v in report.items() if k != "confusion_matrix"}, indent=2))


if __name__ == "__main__":
    main()
