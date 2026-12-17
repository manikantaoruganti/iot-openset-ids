import os
import json
import joblib
import torch
import pandas as pd
import numpy as np
from typing import Dict, Any, List, Union

from ml.data_pipeline.feature_engineering import FeaturePreprocessor
from ml.data_pipeline.encode_labels import LabelEncoderMapper
from ml.training.checkpoint import load_checkpoint
from ml.models.mlp import IoTFlowMLP
from ml.models.autoencoder import IoTFlowAutoencoder
from ml.inference.scoring import compute_prediction_scores
from ml.inference.unknown_rejection import UnknownAttackRejectionPolicy

class ModelNotFoundError(Exception):
    """Raised when trained model artifacts or checkpoints are missing."""
    pass

class IoTInferencePredictor:
    """
    Stable, reusable Python interface for IoT Sentinel AI inference.
    Loads trained checkpoints and preprocessing artifacts from local storage.
    Explicitly raises error if model checkpoint is absent (never returns fake predictions).
    """
    def __init__(
        self,
        classifier_path: str = "artifacts/checkpoints/mlp_classifier.pt",
        scaler_path: str = "artifacts/preprocessors/scaler.joblib",
        label_encoder_path: str = "artifacts/preprocessors/label_encoder.json",
        autoencoder_path: str = "artifacts/checkpoints/autoencoder.pt",
        rejection_policy_path: str = "artifacts/metadata/rejection_policy.json",
        device: str = "cpu"
    ):
        self.device = torch.device(device)
        self.version = "1.0.0-IoT-Sentinel"
        
        if not os.path.exists(classifier_path):
            raise ModelNotFoundError(f"Classifier checkpoint missing at: {classifier_path}. Please train model first.")
        if not os.path.exists(scaler_path):
            raise ModelNotFoundError(f"Scaler artifact missing at: {scaler_path}.")
        if not os.path.exists(label_encoder_path):
            raise ModelNotFoundError(f"Label encoder artifact missing at: {label_encoder_path}.")
            
        # 1. Load Scaler & Label Encoder
        self.scaler: FeaturePreprocessor = joblib.load(scaler_path)
        with open(label_encoder_path, "r") as f:
            encoder_dict = json.load(f)
        self.label_encoder = LabelEncoderMapper.from_dict(encoder_dict)
        
        # 2. Load Classifier Model
        ckpt = load_checkpoint(classifier_path, device=device)
        self.classifier = IoTFlowMLP(
            input_dim=ckpt["input_dim"],
            num_classes=ckpt["num_classes"],
            hidden_dims=ckpt["config"].get("hidden_dims", [128, 64, 32]),
            activation=ckpt["config"].get("activation", "relu"),
            dropout=ckpt["config"].get("dropout", 0.2),
            use_batch_norm=ckpt["config"].get("use_batch_norm", True)
        ).to(self.device)
        self.classifier.load_state_dict(ckpt["state_dict"])
        self.classifier.eval()
        
        # 3. Load Optional Autoencoder
        self.autoencoder = None
        if os.path.exists(autoencoder_path):
            ae_ckpt = load_checkpoint(autoencoder_path, device=device)
            self.autoencoder = IoTFlowAutoencoder(
                input_dim=ae_ckpt["input_dim"],
                hidden_dims=ae_ckpt["config"].get("hidden_dims", [64, 32]),
                latent_dim=ae_ckpt["config"].get("latent_dim", 16)
            ).to(self.device)
            self.autoencoder.load_state_dict(ae_ckpt["state_dict"])
            self.autoencoder.eval()
            
        # 4. Load Rejection Policy
        if os.path.exists(rejection_policy_path):
            with open(rejection_policy_path, "r") as f:
                self.rejection_policy = UnknownAttackRejectionPolicy.from_dict(json.load(f))
        else:
            self.rejection_policy = UnknownAttackRejectionPolicy()

    def predict(self, input_data: Union[pd.DataFrame, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """
        Main inference entrypoint. Accepts pandas DataFrame or list of dict records.
        """
        if isinstance(input_data, list):
            df = pd.DataFrame(input_data)
        elif isinstance(input_data, pd.DataFrame):
            df = input_data.copy()
        else:
            raise ValueError("Input data must be a Pandas DataFrame or list of dict records.")
            
        # Standardize missing columns
        for col in self.scaler.feature_names:
            if col not in df.columns:
                df[col] = 0.0
                
        # Feature transformation
        X_scaled = self.scaler.transform(df)
        X_tensor = torch.tensor(X_scaled, dtype=torch.float32).to(self.device)
        
        # Scoring
        scores = compute_prediction_scores(self.classifier, X_tensor, self.autoencoder)
        
        # Rejection logic
        final_indices, is_rejected, reasons = self.rejection_policy.predict_with_rejection(
            known_class_indices=scores["predicted_class_idx"],
            confidences=scores["confidence"],
            reconstruction_errors=scores["reconstruction_error"]
        )
        
        results = []
        for i in range(len(df)):
            if is_rejected[i]:
                pred_label = "UNKNOWN_ATTACK"
            else:
                pred_label = self.label_encoder.idx_to_label.get(int(final_indices[i]), "UNKNOWN")
                
            record = {
                "sample_idx": i,
                "predicted_label": pred_label,
                "is_rejected": bool(is_rejected[i]),
                "confidence_score": float(scores["confidence"][i]),
                "reconstruction_error": float(scores["reconstruction_error"][i]) if scores["reconstruction_error"] is not None else None,
                "rejection_reason": reasons[i],
                "model_version": self.version
            }
            results.append(record)
            
        return results
