import argparse
import yaml
import os
import json
import numpy as np
import torch

from ml.training.train_baseline import train_baseline_model
from ml.training.train_classifier import train_mlp_classifier
from ml.training.train_autoencoder import train_autoencoder_anomaly_model
from ml.inference.scoring import compute_prediction_scores
from ml.inference.unknown_rejection import UnknownAttackRejectionPolicy

def main():
    parser = argparse.ArgumentParser(description="Train IoT Sentinel Models")
    parser.add_argument("--default-config", type=str, default="configs/default.yaml")
    parser.add_argument("--train-config", type=str, default="configs/training.yaml")
    parser.add_argument("--model", type=str, choices=["all", "baseline", "mlp", "autoencoder"], default="all")
    args = parser.parse_args()

    with open(args.default_config, "r") as f:
        default_cfg = yaml.safe_load(f)
    with open(args.train_config, "r") as f:
        train_cfg = yaml.safe_load(f)

    proc_path = os.path.join(default_cfg["dataset"]["processed_dir"], "processed_dataset.npz")
    if not os.path.exists(proc_path):
        raise FileNotFoundError(f"Processed dataset npz not found at '{proc_path}'. Run prepare_data.py first.")

    data = np.load(proc_path)
    X_train, y_train = data["X_train"], data["y_train"]
    X_val, y_val = data["X_val"], data["y_val"]

    print(f"Loaded train shape: {X_train.shape}, val shape: {X_val.shape}")

    # 1. Baseline Model
    if args.model in ["all", "baseline"]:
        print("--- Training Random Forest Baseline ---")
        base_res = train_baseline_model(X_train, y_train, X_val, y_val, train_cfg.get("baseline", {}))
        print("Baseline Val Metrics:", base_res["metrics"])

    # 2. MLP Classifier
    mlp_model = None
    if args.model in ["all", "mlp"]:
        print("--- Training PyTorch MLP Classifier ---")
        mlp_res = train_mlp_classifier(
            X_train, y_train, X_val, y_val,
            config=train_cfg.get("mlp", {}),
            checkpoint_path="artifacts/checkpoints/mlp_classifier.pt"
        )
        mlp_model = mlp_res["model"]
        print(f"MLP Training Complete in {mlp_res['training_duration']:.2f} seconds.")

    # 3. Autoencoder Anomaly Model
    ae_model = None
    if args.model in ["all", "autoencoder"]:
        print("--- Training PyTorch Autoencoder ---")
        ae_res = train_autoencoder_anomaly_model(
            X_train, y_train, X_val, y_val,
            config=train_cfg.get("autoencoder", {}),
            normal_class_idx=0,
            checkpoint_path="artifacts/checkpoints/autoencoder.pt"
        )
        ae_model = ae_res["model"]
        print(f"Autoencoder Training Complete in {ae_res['training_duration']:.2f} seconds.")

    # 4. Tune Unknown Attack Rejection Thresholds on Validation Data strictly
    if mlp_model is not None:
        print("--- Tuning Unknown Rejection Thresholds on Validation Data ---")
        val_tensor = torch.tensor(X_val, dtype=torch.float32)
        scores = compute_prediction_scores(mlp_model, val_tensor, ae_model)
        
        policy = UnknownAttackRejectionPolicy(
            use_confidence_rejection=train_cfg["rejection"].get("use_confidence_rejection", True),
            use_autoencoder_rejection=train_cfg["rejection"].get("use_autoencoder_rejection", True)
        )
        policy.tune_thresholds(
            val_confidences=scores["confidence"],
            val_recon_errors=scores["reconstruction_error"],
            conf_percentile=train_cfg["rejection"].get("confidence_threshold_percentile", 5.0),
            recon_percentile=train_cfg["rejection"].get("reconstruction_error_percentile", 95.0)
        )
        
        rej_meta_path = "artifacts/metadata/rejection_policy.json"
        os.makedirs("artifacts/metadata", exist_ok=True)
        with open(rej_meta_path, "w") as f:
            json.dump(policy.to_dict(), f, indent=2)
        print("Rejection Policy Saved:", policy.to_dict())

if __name__ == "__main__":
    main()
