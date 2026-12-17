import logging
import os
import json
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any, NamedTuple

from app.core.config import settings
from app.schemas.model import ModelInfo
from app.ml.predictor import Predictor, PyTorchPredictor, MockPredictor

logger = logging.getLogger(__name__)

class ModelArtifacts(NamedTuple):
    """Holds loaded ML components."""
    predictor: Predictor
    model_info: ModelInfo

class ModelLoadingError(Exception):
    """Custom exception for model loading failures."""
    pass

class ModelInfoDiscovered(NamedTuple):
    """Information about a model discovered in the artifacts directory."""
    name: str
    version: str
    path: str

class ModelLoader:
    """
    Loads ML models from configured artifacts directory.
    Handles discovery, metadata parsing, and predictor instantiation.
    """
    def __init__(self, artifacts_dir: str):
        self.artifacts_dir = artifacts_dir
        self.loaded_model_artifacts: Optional[ModelArtifacts] = None
        self.discovered_models: List[ModelInfoDiscovered] = []
        self.loading_status: str = "uninitialized"
        self.loading_error: Optional[str] = None

    def _resolve_artifacts_dir(self) -> str:
        candidates = [
            self.artifacts_dir,
            os.path.join("backend", self.artifacts_dir),
            os.path.join("..", self.artifacts_dir),
            os.path.abspath(self.artifacts_dir)
        ]
        for c in candidates:
            if os.path.isdir(c):
                return c
        return self.artifacts_dir

    @staticmethod
    def load_real_evaluation_artifacts(
        model_dir: Optional[str],
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
        """
        Loads genuine evaluated classification & open-set rejection metrics if present.
        Never fabricates or extrapolates missing metrics (precision, FPR, unseen detection rate).
        """
        eval_payload: Optional[Dict[str, Any]] = None
        candidate_paths = []
        if model_dir:
            candidate_paths.append(os.path.join(model_dir, "evaluation_metrics.json"))
        candidate_paths.extend([
            os.path.join("ml", "experiments", "metrics", "evaluation_metrics.json"),
            os.path.join("..", "ml", "experiments", "metrics", "evaluation_metrics.json"),
            os.path.join("artifacts", "metadata", "evaluation_metrics.json"),
            os.path.join("..", "artifacts", "metadata", "evaluation_metrics.json"),
        ])

        for path in candidate_paths:
            if os.path.exists(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        eval_payload = json.load(f)
                    break
                except Exception as e:
                    logger.warning(f"Failed to read evaluation metrics at {path}: {e}")

        if eval_payload is None and isinstance(metadata, dict) and isinstance(metadata.get("evaluation_metrics"), dict):
            eval_payload = metadata["evaluation_metrics"]

        if not isinstance(eval_payload, dict):
            return None, None

        metrics = eval_payload.get("metrics") if isinstance(eval_payload.get("metrics"), dict) else eval_payload
        confusion_matrix = eval_payload.get("confusion_matrix")
        if confusion_matrix is None and isinstance(metadata, dict):
            confusion_matrix = metadata.get("confusion_matrix")

        required_keys = {"macro_f1", "precision", "recall", "false_positive_rate", "unseen_detection_rate"}
        if not any(k in metrics for k in required_keys):
            return None, confusion_matrix if isinstance(confusion_matrix, dict) else None

        clean_metrics = {
            k: round(float(metrics[k]), 4)
            for k in required_keys
            if k in metrics and metrics[k] is not None
        }
        return (clean_metrics or None), (confusion_matrix if isinstance(confusion_matrix, dict) else None)

    async def discover_models(self, force_refresh: bool = False) -> List[ModelInfoDiscovered]:
        if self.discovered_models and not force_refresh:
            return self.discovered_models

        resolved_dir = self._resolve_artifacts_dir()
        self.discovered_models = []
        if not os.path.isdir(resolved_dir):
            logger.warning(f"Model artifacts directory not found: {resolved_dir}")
            return self.discovered_models

        logger.info(f"Discovering models in: {resolved_dir}")
        for item_name in sorted(os.listdir(resolved_dir)):
            item_path = os.path.join(resolved_dir, item_name)
            if os.path.isdir(item_path):
                metadata_path = os.path.join(item_path, "metadata.json")
                if os.path.exists(metadata_path):
                    try:
                        with open(metadata_path, 'r', encoding="utf-8") as f:
                            metadata = json.load(f)

                        model_name = metadata.get("name")
                        model_version = metadata.get("version")

                        if model_name and model_version:
                            self.discovered_models.append(ModelInfoDiscovered(
                                name=model_name,
                                version=str(model_version),
                                path=item_path
                            ))
                            logger.info(f"Discovered model: {model_name} v{model_version} at {item_path}")
                    except Exception as e:
                        logger.error(f"Failed to load or parse metadata from {metadata_path}: {e}")
                else:
                    parts = item_name.split('_v')
                    if len(parts) == 2:
                        model_name, model_version = parts
                        self.discovered_models.append(ModelInfoDiscovered(
                            name=model_name,
                            version=model_version,
                            path=item_path
                        ))

        return self.discovered_models

    async def load_primary_model(self) -> Optional[ModelArtifacts]:
        if self.loaded_model_artifacts:
            return self.loaded_model_artifacts

        if settings.MOCK_INFERENCE_MODE:
            logger.info("Mock inference mode is explicitly enabled in settings.")
            mock_predictor = MockPredictor()
            mock_info = ModelInfo(
                model_id="mock-model-v1.0",
                name="Mock IoT Classifier",
                version="1.0",
                description="Deterministic mock model enabled only when MOCK_INFERENCE_MODE=true.",
                task="classification",
                availability="available",
                architecture="Mock Deterministic Rule Classifier",
                status="Mock Mode",
                evaluation_available=False,
                is_mock=True,
                metadata={"mock_mode": True, "evaluation_status": "mock_unverified"},
                metrics=None,
                confusion_matrix=None,
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            self.loading_status = "mock"
            self.loading_error = None
            self.loaded_model_artifacts = ModelArtifacts(
                predictor=mock_predictor,
                model_info=mock_info
            )
            return self.loaded_model_artifacts

        discovered = await self.discover_models(force_refresh=True)
        if not discovered:
            self.loading_status = "not_configured"
            self.loading_error = f"No model artifacts discovered in '{self._resolve_artifacts_dir()}'."
            logger.error(self.loading_error)
            return None

        primary_model_info = discovered[0]
        model_dir = primary_model_info.path
        logger.info(f"Loading primary model from: {model_dir}")

        try:
            metadata_path = os.path.join(model_dir, "metadata.json")
            metadata: Dict[str, Any] = {}
            if os.path.exists(metadata_path):
                with open(metadata_path, "r", encoding="utf-8") as f:
                    metadata = json.load(f)

            predictor = PyTorchPredictor.load_from_dir(model_dir)
            real_metrics, real_cm = self.load_real_evaluation_artifacts(model_dir, metadata)

            enriched_metadata = dict(metadata)
            enriched_metadata["evaluation_status"] = "evaluated" if real_metrics else "not_evaluated_on_test_set"
            enriched_metadata["model_dir"] = model_dir

            model_info = ModelInfo(
                model_id=f"{primary_model_info.name}_{primary_model_info.version.replace('.', '-')}",
                name=primary_model_info.name,
                version=primary_model_info.version,
                description=metadata.get(
                    "description",
                    "PyTorch MLP Classifier with Benign-Manifold Autoencoder Anomaly Detection on CIC-IoT-2023."
                ),
                task=metadata.get("task", "classification"),
                supported_input_format="csv",
                availability="available",
                architecture="PyTorch MLP + Benign-Manifold Autoencoder Rejection",
                status="Active",
                loading_error=None,
                evaluation_available=bool(real_metrics),
                is_mock=False,
                metadata=enriched_metadata,
                metrics=real_metrics,
                confusion_matrix=real_cm,
                trained_at=metadata.get("trained_at", datetime.now(timezone.utc).isoformat()),
                created_at=datetime.now(timezone.utc).isoformat(),
            )

            self.loading_status = "loaded"
            self.loading_error = None
            self.loaded_model_artifacts = ModelArtifacts(
                predictor=predictor,
                model_info=model_info
            )
            logger.info(f"Successfully loaded primary model: {model_info.name} v{model_info.version}")
            return self.loaded_model_artifacts

        except Exception as e:
            self.loading_status = "loading_error"
            self.loading_error = str(e)
            self.loaded_model_artifacts = None
            logger.error(f"Error loading model from {model_dir}: {e}", exc_info=True)
            raise ModelLoadingError(f"Failed to load model: {e}")

    def get_loaded_artifacts(self) -> Optional[ModelArtifacts]:
        return self.loaded_model_artifacts
