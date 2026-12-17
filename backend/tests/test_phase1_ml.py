import json
import joblib
import numpy as np
import pandas as pd
import pytest
import torch
from pathlib import Path
from sklearn.preprocessing import StandardScaler

from app.core.config import settings
from app.ml.architectures import IoTFlowMLP, IoTFlowAutoencoder
from app.ml.predictor import PyTorchPredictor
from app.services import prediction_service, model_service

pytestmark = pytest.mark.asyncio


def _create_temp_model_dir(tmp_path: Path, include_scaler: bool = True):
    feature_cols = [f"feat_{i}" for i in range(4)]
    model_dir = tmp_path / "IoT_Sentinel_MLP_v1.0"
    model_dir.mkdir(parents=True, exist_ok=True)

    mlp = IoTFlowMLP(input_dim=4, num_classes=3, hidden_dims=[8], dropout=0.0)
    ae = IoTFlowAutoencoder(input_dim=4, hidden_dims=[4], latent_dim=2)
    torch.save(mlp.state_dict(), model_dir / "model.pt")
    torch.save(ae.state_dict(), model_dir / "autoencoder.pt")

    if include_scaler:
        scaler = StandardScaler()
        scaler.fit(np.array([[10.0, 20.0, 30.0, 40.0], [12.0, 22.0, 32.0, 42.0]], dtype=np.float32))
        joblib.dump(scaler, model_dir / "scaler.joblib")

    metadata = {
        "name": "IoT_Sentinel_MLP",
        "version": "1.0",
        "task": "classification",
        "feature_columns": feature_cols,
        "input_dim": 4,
        "num_classes": 3,
        "hidden_dims": [8],
        "ae_hidden_dims": [4],
        "ae_latent_dim": 2,
        "dropout": 0.0,
        "label_to_idx": {"BenignTraffic": 0, "DDoS-SYN_Flood": 1, "Mirai-udpplain": 2},
        "idx_to_label": {"0": "BenignTraffic", "1": "DDoS-SYN_Flood", "2": "Mirai-udpplain"},
        "normal_label": "BenignTraffic",
        "validation_accuracy": 0.78,
        "rejection_policy": {
            "confidence_threshold": 0.5,
            "reconstruction_threshold": 2.0,
            "use_confidence_rejection": True,
            "use_autoencoder_rejection": True,
        },
    }
    (model_dir / "metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
    return model_dir, feature_cols


def test_pytorch_predictor_rejects_missing_scaler(tmp_path: Path):
    model_dir, _ = _create_temp_model_dir(tmp_path, include_scaler=False)
    with pytest.raises(FileNotFoundError, match="scaler"):
        PyTorchPredictor.load_from_dir(str(model_dir))


def test_pytorch_predictor_rejects_incompatible_schema_and_non_numeric(tmp_path: Path):
    model_dir, feature_cols = _create_temp_model_dir(tmp_path, include_scaler=True)
    predictor = PyTorchPredictor.load_from_dir(str(model_dir))

    # Missing required column
    bad_df = pd.DataFrame({"feat_0": [1.0], "feat_1": [2.0]})
    with pytest.raises(ValueError, match="Incompatible input schema"):
        predictor.extract_features(bad_df)

    # Non-numeric garbage values
    text_df = pd.DataFrame({c: ["not_a_number"] for c in feature_cols})
    with pytest.raises(ValueError, match="non-numeric"):
        predictor.extract_features(text_df)


def test_pytorch_predictor_feature_order_and_nan_imputation(tmp_path: Path):
    model_dir, feature_cols = _create_temp_model_dir(tmp_path, include_scaler=True)
    predictor = PyTorchPredictor.load_from_dir(str(model_dir))

    # Reversed columns + NaN/Inf -> imputed with training mean -> exact 0.0 in scaled space
    df = pd.DataFrame({
        "feat_3": [np.inf],
        "feat_2": [np.nan],
        "feat_1": [21.0],
        "feat_0": [11.0],
    })
    X_scaled, _ = predictor.extract_features(df)
    assert X_scaled.shape == (1, 4)
    assert np.allclose(X_scaled, np.zeros((1, 4), dtype=np.float32), atol=1e-5)


async def test_pytorch_predictor_ae_does_not_override_known_attack(tmp_path: Path, monkeypatch):
    model_dir, feature_cols = _create_temp_model_dir(tmp_path, include_scaler=True)
    predictor = PyTorchPredictor.load_from_dir(str(model_dir))

    # Row 0: confident BenignTraffic with high recon -> rejected
    # Row 1: confident Known Attack with high recon -> NOT rejected
    # Row 2: low confidence -> rejected
    def fake_batch(_X):
        return (
            np.array([0, 1, 1]),
            np.array([0.95, 0.95, 0.30]),
            np.array([10.0, 10.0, 0.1]),
        )

    monkeypatch.setattr(predictor, "run_inference_batch", fake_batch)
    df = pd.DataFrame({c: [11.0, 11.0, 11.0] for c in feature_cols})
    res = await predictor.predict(df)

    assert res[0]["category"] == "potential_unknown_attack"
    assert res[1]["category"] == "known_attack"
    assert res[1]["label"] == "DDoS-SYN_Flood"
    assert res[2]["category"] == "potential_unknown_attack"


async def test_real_mode_missing_model_never_activates_mock(tmp_path: Path, monkeypatch):
    empty_dir = tmp_path / "empty_models"
    empty_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(settings, "MOCK_INFERENCE_MODE", False)
    monkeypatch.setattr(prediction_service.model_loader, "artifacts_dir", str(empty_dir))
    monkeypatch.setattr(prediction_service.model_loader, "discovered_models", [])
    monkeypatch.setattr(prediction_service.model_loader, "loaded_model_artifacts", None)

    await prediction_service.initialize_ml_components()
    state = prediction_service.get_runtime_model_state()

    assert state["predictor_loaded"] is False
    assert state["loading_status"] == "not_configured"
    assert state["model_info"] is None

    # Registry must not emit fabricated metrics
    models = await model_service.get_available_models()
    for m in models:
        assert m.metrics is None or "0.892" not in str(m.metrics)
