import os
import json
import logging
import joblib
import numpy as np
import pandas as pd
import torch

from typing import List, Dict, Any, Optional, Tuple
from app.ml.architectures import IoTFlowMLP, IoTFlowAutoencoder
from app.schemas.prediction import PredictionResult, PredictionSummary

logger = logging.getLogger(__name__)

class Predictor:
    """Base class for ML predictors."""
    def __init__(self, model_path: str):
        self.model_path = model_path
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    def load_model(self):
        raise NotImplementedError

    async def predict(self, data: pd.DataFrame) -> List[Dict[str, Any]]:
        raise NotImplementedError


class PyTorchPredictor(Predictor):
    """
    Production-grade Predictor loading PyTorch IoTFlowMLP classifier,
    IoTFlowAutoencoder unknown-attack detector, fitted StandardScaler,
    and calibrated rejection thresholds.
    """
    def __init__(self, model_dir: str):
        super().__init__(model_path=model_dir)
        self.model_dir = model_dir
        self.mlp_model: Optional[IoTFlowMLP] = None
        self.ae_model: Optional[IoTFlowAutoencoder] = None
        self.scaler = None
        self.metadata: Dict[str, Any] = {}
        self.feature_columns: List[str] = []
        self.label_to_idx: Dict[str, int] = {}
        self.idx_to_label: Dict[int, str] = {}
        self.normal_label: str = "BenignTraffic"
        self.conf_threshold: float = 0.5135
        self.recon_threshold: float = 2.9531
        self.use_confidence_rejection: bool = True
        self.use_autoencoder_rejection: bool = True
        self.load_model()

    def load_model(self):
        logger.info(f"Loading PyTorchPredictor from directory: {self.model_dir}")
        metadata_path = os.path.join(self.model_dir, "metadata.json")
        if not os.path.exists(metadata_path):
            raise FileNotFoundError(f"metadata.json not found in {self.model_dir}")

        with open(metadata_path, "r", encoding="utf-8") as f:
            self.metadata = json.load(f)

        self.feature_columns = self.metadata.get("feature_columns", [])
        if not self.feature_columns or not isinstance(self.feature_columns, list):
            raise ValueError(f"metadata.json in {self.model_dir} must define a non-empty 'feature_columns' list.")

        self.label_to_idx = self.metadata.get("label_to_idx", {})
        raw_idx_to_label = self.metadata.get("idx_to_label", {})
        self.idx_to_label = {int(k): v for k, v in raw_idx_to_label.items()}
        if not self.idx_to_label:
            raise ValueError(f"metadata.json in {self.model_dir} must define non-empty 'idx_to_label' mappings.")

        self.normal_label = self.metadata.get("normal_label", "BenignTraffic")

        rejection_policy = self.metadata.get("rejection_policy", {})
        self.conf_threshold = float(rejection_policy.get("confidence_threshold", 0.5135))
        self.recon_threshold = float(rejection_policy.get("reconstruction_threshold", 2.9531))
        self.use_confidence_rejection = bool(rejection_policy.get("use_confidence_rejection", True))
        self.use_autoencoder_rejection = bool(rejection_policy.get("use_autoencoder_rejection", True))

        input_dim = int(self.metadata.get("input_dim", len(self.feature_columns)))
        if input_dim != len(self.feature_columns):
            raise ValueError(
                f"Model metadata mismatch: input_dim ({input_dim}) != len(feature_columns) ({len(self.feature_columns)})."
            )
        num_classes = int(self.metadata.get("num_classes", len(self.idx_to_label)))
        if num_classes != len(self.idx_to_label):
            raise ValueError(
                f"Model metadata mismatch: num_classes ({num_classes}) != len(idx_to_label) ({len(self.idx_to_label)})."
            )
        hidden_dims = self.metadata.get("hidden_dims", [128, 64, 32])

        # Load MLP classifier
        mlp_path = os.path.join(self.model_dir, "model.pt")
        if not os.path.exists(mlp_path):
            raise FileNotFoundError(f"MLP weights not found at {mlp_path}")

        self.mlp_model = IoTFlowMLP(
            input_dim=input_dim,
            num_classes=num_classes,
            hidden_dims=hidden_dims,
            dropout=float(self.metadata.get("dropout") or 0.2)
        )
        mlp_state = torch.load(mlp_path, map_location=self.device, weights_only=True)
        self.mlp_model.load_state_dict(mlp_state)
        self.mlp_model.to(self.device)
        self.mlp_model.eval()

        # Load Autoencoder
        ae_path = os.path.join(self.model_dir, "autoencoder.pt")
        if os.path.exists(ae_path):
            ae_hidden_dims = self.metadata.get("ae_hidden_dims", [64, 32])
            ae_latent_dim = int(self.metadata.get("ae_latent_dim", 16))
            self.ae_model = IoTFlowAutoencoder(
                input_dim=input_dim,
                hidden_dims=ae_hidden_dims,
                latent_dim=ae_latent_dim,
            )
            ae_state = torch.load(ae_path, map_location=self.device, weights_only=True)
            self.ae_model.load_state_dict(ae_state)
            self.ae_model.to(self.device)
            self.ae_model.eval()
            logger.info("Autoencoder loaded for benign-manifold anomaly scoring.")
        else:
            if self.use_autoencoder_rejection:
                raise FileNotFoundError(
                    f"Autoencoder weights required by rejection_policy not found at {ae_path}"
                )
            self.ae_model = None

        # Load fitted StandardScaler (required — never silently run inference on unscaled features)
        scaler_path = os.path.join(self.model_dir, "scaler.joblib")
        if not os.path.exists(scaler_path):
            scaler_path = os.path.join(self.model_dir, "preprocessor.pkl")

        if not os.path.exists(scaler_path):
            raise FileNotFoundError(
                f"Required fitted scaler artifact (scaler.joblib / preprocessor.pkl) not found in {self.model_dir}"
            )

        self.scaler = joblib.load(scaler_path)
        if self.scaler is None or not hasattr(self.scaler, "transform"):
            raise RuntimeError(f"Loaded scaler from {scaler_path} is invalid or lacks transform().")

        scaler_dim = getattr(self.scaler, "n_features_in_", input_dim)
        if int(scaler_dim) != input_dim:
            raise ValueError(
                f"Scaler feature dimension ({scaler_dim}) does not match model input_dim ({input_dim})."
            )
        logger.info(f"Scaler loaded and validated from {scaler_path} (n_features_in_={scaler_dim})")

        logger.info(
            f"PyTorchPredictor loaded successfully on {self.device}. "
            f"Classes: {num_classes}, Features: {input_dim}, "
            f"ConfThresh: {self.conf_threshold:.4f}, ReconThresh: {self.recon_threshold:.4f}"
        )

    def extract_features(self, df: pd.DataFrame) -> Tuple[np.ndarray, pd.DataFrame]:
        """Validates schema, enforces exact 46-feature order, handles NaN/Inf safely, and scales features."""
        if df is None or df.empty:
            raise ValueError("Input dataset batch is empty; cannot run inference.")

        missing_cols = [col for col in self.feature_columns if col not in df.columns]
        if missing_cols:
            preview = missing_cols[:10]
            suffix = "..." if len(missing_cols) > 10 else ""
            raise ValueError(
                f"Incompatible input schema: missing {len(missing_cols)} required feature column(s): {preview}{suffix}"
            )

        df_ordered = df[self.feature_columns].copy()

        # Verify all required feature columns are numeric (reject non-numeric text columns)
        non_numeric_cols = []
        for col in self.feature_columns:
            series = df_ordered[col]
            if not pd.api.types.is_numeric_dtype(series):
                originally_present = series.notna() & (series.astype(str).str.strip() != "")
                coerced = pd.to_numeric(series, errors="coerce")
                if bool((originally_present & coerced.isna()).any()):
                    non_numeric_cols.append(col)
                else:
                    df_ordered[col] = coerced

        if non_numeric_cols:
            preview = non_numeric_cols[:10]
            suffix = "..." if len(non_numeric_cols) > 10 else ""
            raise ValueError(
                f"Incompatible input schema: non-numeric values found in feature column(s): {preview}{suffix}"
            )

        # Training dropped rows with NaN/Inf before fitting StandardScaler.
        # At inference time, convert +/-inf to NaN and impute with the fitted scaler's training means
        # (so missing/non-finite cells map to 0.0 in standardized space rather than raw-zero spikes).
        df_numeric = df_ordered.replace([np.inf, -np.inf], np.nan)
        non_finite_count = int(df_numeric.isna().sum().sum())
        if non_finite_count > 0:
            logger.warning(
                f"Detected {non_finite_count} missing or non-finite feature cell(s) in batch of {len(df_numeric)} rows; "
                "imputing with fitted training feature means."
            )
            scaler_means = getattr(self.scaler, "mean_", None)
            if scaler_means is None or len(scaler_means) != len(self.feature_columns):
                raise RuntimeError(
                    "Cannot impute missing/non-finite inference values consistently because fitted scaler lacks mean_."
                )
            fill_map = {col: float(scaler_means[idx]) for idx, col in enumerate(self.feature_columns)}
            df_numeric = df_numeric.fillna(value=fill_map)

        X_raw = df_numeric.to_numpy(dtype=np.float32)

        if self.scaler is None:
            raise RuntimeError("Scaler is not loaded; refusing to pass unscaled features to the model.")

        try:
            X_scaled = self.scaler.transform(X_raw).astype(np.float32)
        except Exception as e:
            raise RuntimeError(f"Feature scaling failed; refusing unscaled inference: {e}") from e

        if X_scaled.shape != (len(df), len(self.feature_columns)):
            raise RuntimeError(
                f"Scaled feature matrix shape mismatch: expected {(len(df), len(self.feature_columns))}, got {X_scaled.shape}"
            )
        if not np.isfinite(X_scaled).all():
            raise RuntimeError("Scaled feature matrix contains NaN or Inf values after transformation.")

        return X_scaled, df

    def run_inference_batch(self, X_scaled: np.ndarray) -> Tuple[np.ndarray, np.ndarray, Optional[np.ndarray]]:
        """Executes forward pass for MLP and Autoencoder on scaled feature array."""
        with torch.no_grad():
            tensor_x = torch.tensor(X_scaled, dtype=torch.float32).to(self.device)
            logits = self.mlp_model(tensor_x)
            probs = torch.softmax(logits, dim=1)
            confidences, preds = torch.max(probs, dim=1)

            conf_np = confidences.cpu().numpy()
            preds_np = preds.cpu().numpy()

            if self.ae_model is not None:
                recon_errors = self.ae_model.compute_reconstruction_error(tensor_x)
                recon_np = recon_errors.cpu().numpy()
            else:
                recon_np = None

        return preds_np, conf_np, recon_np

    async def predict(self, data: pd.DataFrame) -> List[Dict[str, Any]]:
        """Performs full prediction on dataframe."""
        X_scaled, _ = self.extract_features(data)
        preds, confs, recons = self.run_inference_batch(X_scaled)

        results = []
        for i in range(len(data)):
            pred_idx = int(preds[i])
            conf = float(confs[i])
            recon = float(recons[i]) if recons is not None else None
            predicted_label = self.idx_to_label.get(pred_idx, f"Class_{pred_idx}")

            is_normal_prediction = (predicted_label == self.normal_label)
            category = "normal" if is_normal_prediction else "known_attack"
            reason = None
            status = "Normal" if is_normal_prediction else "Known Attack"

            # Open-set unknown rejection logic:
            # 1. Classifier confidence rejection applies to all predictions.
            # 2. Benign-trained Autoencoder MSE rejection applies ONLY when the classifier
            #    predicts Normal traffic; it must not override confident Known Attack predictions
            #    because known attacks also lie outside the BenignTraffic manifold.
            if self.use_confidence_rejection and conf < self.conf_threshold:
                category = "potential_unknown_attack"
                predicted_label = "potential_unknown"
                status = "Unseen / Rejected"
                reason = f"Low classifier confidence ({conf:.4f} < {self.conf_threshold:.4f})"
            elif (
                self.use_autoencoder_rejection
                and is_normal_prediction
                and recon is not None
                and recon > self.recon_threshold
            ):
                category = "potential_unknown_attack"
                predicted_label = "potential_unknown"
                status = "Unseen / Rejected"
                reason = (
                    f"Benign prediction rejected by autoencoder reconstruction anomaly "
                    f"({recon:.4f} > {self.recon_threshold:.4f})"
                )

            results.append({
                "label": predicted_label,
                "prediction": predicted_label,
                "category": category,
                "status": status,
                "confidence_score": round(conf, 4),
                "confidence": round(conf, 4),
                "reconstruction_error": round(recon, 4) if recon is not None else None,
                "rejection_reason": reason,
            })

        return results

    @classmethod
    def load_from_dir(cls, model_dir: str):
        return cls(model_dir=model_dir)


class MockPredictor(Predictor):
    """Fallback mock predictor for offline dev testing."""
    def __init__(self):
        super().__init__(model_path="mock")
        self.mock_data_counter = 0

    def load_model(self):
        pass

    async def predict(self, data: pd.DataFrame) -> List[Dict[str, Any]]:
        num_samples = len(data)
        results = []
        for i in range(num_samples):
            idx = self.mock_data_counter + i
            if idx % 3 == 0:
                label = "BenignTraffic"
                category = "normal"
                status = "Normal"
                score = 0.95
                reason = None
            elif idx % 3 == 1:
                label = "DDoS-SYN_Flood"
                category = "known_attack"
                status = "Known Attack"
                score = 0.88
                reason = None
            else:
                label = "potential_unknown"
                category = "potential_unknown_attack"
                status = "Unseen / Rejected"
                score = 0.45
                reason = "Confidence score below threshold (0.45 < 0.51)"

            results.append({
                "label": label,
                "prediction": label,
                "category": category,
                "status": status,
                "confidence_score": score,
                "confidence": score,
                "reconstruction_error": 0.12,
                "rejection_reason": reason,
            })
        self.mock_data_counter += num_samples
        return results
