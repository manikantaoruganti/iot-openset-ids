import logging
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from app.db.session import get_db_session
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.repository import (
    list_models_db,
    get_model_by_id_db,
    save_model_metadata,
    update_model_availability_db,
)
from app.schemas.model import ModelInfo
from app.ml.model_loader import ModelLoader
from app.services.prediction_service import model_loader as runtime_model_loader, get_runtime_model_state

logger = logging.getLogger(__name__)


def _build_model_info_from_db(
    model_db,
    current_availability: str,
    runtime_state: Optional[Dict[str, Any]] = None,
) -> ModelInfo:
    meta = dict(model_db.model_metadata) if isinstance(model_db.model_metadata, dict) else {}
    is_mock = bool(meta.get("mock_mode")) or str(model_db.id).startswith("mock-")

    runtime_info: Optional[ModelInfo] = (runtime_state or {}).get("model_info")
    is_runtime_active = (
        runtime_info is not None
        and runtime_info.model_id == model_db.id
        and bool((runtime_state or {}).get("predictor_loaded"))
    )
    loading_error = meta.get("loading_error")
    if runtime_info is not None and runtime_info.model_id == model_db.id and runtime_info.loading_error:
        loading_error = runtime_info.loading_error

    model_dir = meta.get("model_dir")
    real_metrics, real_cm = (
        (None, None)
        if is_mock
        else ModelLoader.load_real_evaluation_artifacts(model_dir, meta)
    )
    if runtime_info is not None and runtime_info.model_id == model_db.id and runtime_info.metrics is not None:
        real_metrics = runtime_info.metrics
        real_cm = runtime_info.confusion_matrix

    trained_at_str = None
    if model_db.trained_at:
        trained_at_str = model_db.trained_at.isoformat() if hasattr(model_db.trained_at, "isoformat") else str(model_db.trained_at)

    created_at_str = (
        model_db.created_at.isoformat()
        if model_db.created_at and hasattr(model_db.created_at, "isoformat")
        else (str(model_db.created_at) if model_db.created_at else datetime.now(timezone.utc).isoformat())
    )

    if current_availability == "loading_error":
        status_str = "Error"
    elif is_mock and is_runtime_active:
        status_str = "Mock Mode"
    elif is_runtime_active and current_availability == "available":
        status_str = "Active"
    elif current_availability == "available":
        status_str = "Registered (Not Loaded)"
    else:
        status_str = "Inactive"

    meta["evaluation_status"] = (
        "mock_unverified"
        if is_mock
        else ("evaluated" if real_metrics else "not_evaluated_on_test_set")
    )

    return ModelInfo(
        model_id=model_db.id,
        name=model_db.name,
        version=model_db.version,
        description=model_db.description or meta.get("description") or "PyTorch MLP Classifier with Benign-Manifold Autoencoder Anomaly Detection on CIC-IoT-2023.",
        task=model_db.task,
        supported_input_format=model_db.supported_input_format,
        availability=current_availability,
        architecture="Mock Deterministic Rule Classifier" if is_mock else "PyTorch MLP + Benign-Manifold Autoencoder Rejection",
        status=status_str,
        loading_error=loading_error,
        evaluation_available=bool(real_metrics),
        is_mock=is_mock,
        metadata=meta,
        metrics=real_metrics,
        confusion_matrix=real_cm,
        trained_at=trained_at_str,
        created_at=created_at_str,
    )


async def get_available_models() -> List[ModelInfo]:
    """
    Retrieves registered models, reflecting the actual runtime loaded model state
    and physical artifact availability without fabricating performance metrics.
    """
    runtime_state = get_runtime_model_state()
    mock_mode = runtime_state["mock_inference_mode"]
    runtime_info: Optional[ModelInfo] = runtime_state.get("model_info")

    async with get_db_session() as db:
        registered_models = await list_models_db(db)

        if not registered_models:
            if runtime_info is not None:
                await save_model_metadata(db, runtime_info)
                return [runtime_info]
            return []

        discovered_artifacts = await runtime_model_loader.discover_models(force_refresh=True)
        updated_models_info: List[ModelInfo] = []

        for model_db in registered_models:
            try:
                is_mock_record = str(model_db.id).startswith("mock-") or (
                    isinstance(model_db.model_metadata, dict) and bool(model_db.model_metadata.get("mock_mode"))
                )
                # Hide historical mock DB records when real-model inference mode is active
                if not mock_mode and is_mock_record:
                    continue

                current_availability = model_db.availability
                if runtime_info is not None and runtime_info.model_id == model_db.id:
                    current_availability = runtime_info.availability
                elif not is_mock_record:
                    is_artifact_present = any(
                        da.name == model_db.name and da.version == model_db.version
                        for da in discovered_artifacts
                    )
                    if is_artifact_present and model_db.availability not in ["available", "loading_error"]:
                        current_availability = "available"
                    elif not is_artifact_present and model_db.availability == "available":
                        current_availability = "not_configured"

                if current_availability != model_db.availability:
                    await update_model_availability_db(db, model_db.id, current_availability)

                updated_models_info.append(_build_model_info_from_db(model_db, current_availability, runtime_state))

            except Exception as e:
                logger.error(f"Error processing model {model_db.id}: {e}")
                updated_models_info.append(_build_model_info_from_db(model_db, "loading_error", runtime_state))

        if not updated_models_info and runtime_info is not None:
            return [runtime_info]

        return updated_models_info


async def get_model_by_id(model_id: str) -> Optional[ModelInfo]:
    """
    Retrieves detailed information for a specific model using real runtime & evaluation state.
    """
    runtime_state = get_runtime_model_state()
    async with get_db_session() as db:
        model_db = await get_model_by_id_db(db, model_id)
        if not model_db:
            return None
        return _build_model_info_from_db(model_db, model_db.availability, runtime_state)

async def register_model(db_session: AsyncSession, model_info: ModelInfo):
    """Registers a new model or updates an existing one in the database."""
    await save_model_metadata(db_session, model_info)
