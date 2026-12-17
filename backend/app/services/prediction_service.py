import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple

import pandas as pd
from fastapi import HTTPException
from starlette.status import HTTP_400_BAD_REQUEST, HTTP_500_INTERNAL_SERVER_ERROR, HTTP_503_SERVICE_UNAVAILABLE

from app.core.config import settings
from app.db.session import get_db_session
from app.db.repository import (
    save_analysis_record,
    get_analysis_by_id_db,
    get_dataset_by_id_db,
    get_model_by_id_db,
    save_model_metadata,
    update_model_availability_db,
    save_flow_predictions_db,
    get_flow_predictions_db,
)
from app.ml.model_loader import ModelLoader, ModelLoadingError
from app.ml.predictor import Predictor
from app.schemas.prediction import (
    PredictionResult,
    PredictionSummary,
    PredictionAnalysisResult,
    FlowPredictionItem,
    FlowPredictionListResponse,
)
from app.schemas.model import ModelInfo

logger = logging.getLogger(__name__)

model_loader = ModelLoader(settings.MODEL_ARTIFACTS_DIR)
predictor: Optional[Predictor] = None
current_model_info: Optional[ModelInfo] = None
ml_loading_status: str = "uninitialized"
ml_loading_error: Optional[str] = None


def get_runtime_model_state() -> Dict[str, Any]:
    """Returns accurate runtime state of the loaded ML predictor and loader."""
    return {
        "predictor_loaded": predictor is not None,
        "mock_inference_mode": bool(settings.MOCK_INFERENCE_MODE),
        "loading_status": ml_loading_status,
        "loading_error": ml_loading_error,
        "model_info": current_model_info,
    }


async def initialize_ml_components():
    """
    Initializes ML components and records accurate model availability in the database.
    When MOCK_INFERENCE_MODE=false, never falls back silently to MockPredictor.
    """
    global predictor, current_model_info, ml_loading_status, ml_loading_error

    logger.info(f"Initializing ML components (MOCK_INFERENCE_MODE={settings.MOCK_INFERENCE_MODE})...")
    model_loader.loaded_model_artifacts = None
    try:
        model_artifacts = await model_loader.load_primary_model()
        if not model_artifacts:
            predictor = None
            ml_loading_status = model_loader.loading_status or "not_configured"
            ml_loading_error = model_loader.loading_error or "No ML model artifacts found."
            current_model_info = None
            logger.error(f"ML initialization failed (no fallback to mock): {ml_loading_error}")
            return

        predictor = model_artifacts.predictor
        current_model_info = model_artifacts.model_info
        ml_loading_status = "mock" if current_model_info.is_mock else "loaded"
        ml_loading_error = None

        async with get_db_session() as db:
            await save_model_metadata(db, current_model_info)
            await update_model_availability_db(db, current_model_info.model_id, current_model_info.availability)

        logger.info(f"ML components initialized: {current_model_info.name} v{current_model_info.version} (status={ml_loading_status})")

    except Exception as e:
        predictor = None
        ml_loading_status = "loading_error"
        ml_loading_error = str(e)
        logger.error(f"Failed to initialize real ML components (mock fallback disabled): {e}", exc_info=True)

        # Record loading_error state for discovered model if possible
        discovered = model_loader.discovered_models
        if discovered:
            primary = discovered[0]
            failed_id = f"{primary.name}_{primary.version.replace('.', '-')}"
            current_model_info = ModelInfo(
                model_id=failed_id,
                name=primary.name,
                version=primary.version,
                description="Primary ML model failed to load.",
                task="classification",
                availability="loading_error",
                architecture="PyTorch MLP + Benign-Manifold Autoencoder Rejection",
                status="Error",
                loading_error=ml_loading_error,
                evaluation_available=False,
                is_mock=False,
                metadata={"loading_error": ml_loading_error},
                metrics=None,
                confusion_matrix=None,
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            try:
                async with get_db_session() as db:
                    await save_model_metadata(db, current_model_info)
                    await update_model_availability_db(db, current_model_info.model_id, "loading_error")
            except Exception as db_err:
                logger.warning(f"Could not persist model loading_error state to DB: {db_err}")
        else:
            current_model_info = None

async def analyze_dataset_for_predictions(
    dataset_id: str,
    dataset_path: str,
    max_rows: Optional[int] = None
) -> str:
    """
    Performs inference on a registered dataset using chunked reading.
    Computes summary counts, attack distributions, and saves flow records.
    """
    global predictor, current_model_info
    if predictor is None or current_model_info is None:
        await initialize_ml_components()

    if predictor is None or current_model_info is None:
        raise HTTPException(
            status_code=HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"ML inference model is unavailable ({ml_loading_status}): {ml_loading_error or 'Model not loaded.'}",
        )

    if not os.path.exists(dataset_path):
        raise HTTPException(status_code=HTTP_400_BAD_REQUEST, detail=f"Dataset file not found at: {dataset_path}")

    try:
        logger.info(f"Starting inference analysis for dataset ID {dataset_id} at {dataset_path}")
        chunksize = 2000
        total_samples = 0
        normal_count = 0
        known_attack_count = 0
        potential_unknown_count = 0
        attacks_counter: Dict[str, int] = {}
        flow_records: List[Dict[str, Any]] = []
        max_flows_to_persist = 1000

        # Safety upper bound for responsive web inference if not specified
        scan_limit = max_rows if max_rows is not None else 25000

        for chunk in pd.read_csv(dataset_path, chunksize=chunksize, low_memory=False):
            if scan_limit and total_samples >= scan_limit:
                break
            if scan_limit and (total_samples + len(chunk) > scan_limit):
                chunk = chunk.iloc[:(scan_limit - total_samples)]

            try:
                preds_chunk = await predictor.predict(chunk)
            except ValueError as schema_err:
                raise HTTPException(
                    status_code=HTTP_400_BAD_REQUEST,
                    detail=str(schema_err),
                ) from schema_err

            for idx_in_chunk, pred in enumerate(preds_chunk):
                flow_idx = total_samples + idx_in_chunk + 1
                cat = pred.get("category", "unknown")
                lbl = pred.get("label", "unknown")

                if cat == "normal":
                    normal_count += 1
                elif cat == "known_attack":
                    known_attack_count += 1
                    attacks_counter[lbl] = attacks_counter.get(lbl, 0) + 1
                elif cat == "potential_unknown_attack":
                    potential_unknown_count += 1

                if len(flow_records) < max_flows_to_persist:
                    row = chunk.iloc[idx_in_chunk]
                    proto = (
                        "TCP" if row.get("TCP", 0) == 1
                        else ("UDP" if row.get("UDP", 0) == 1
                        else ("ICMP" if row.get("ICMP", 0) == 1
                        else "OTHER"))
                    )
                    flow_records.append({
                        "flow_index": flow_idx,
                        "flow_id": f"FLW-{flow_idx:06d}",
                        "prediction": lbl,
                        "category": cat,
                        "status": pred.get("status", "Unknown"),
                        "confidence": pred.get("confidence_score", pred.get("confidence", 0.0)),
                        "reconstruction_error": pred.get("reconstruction_error"),
                        "rejection_reason": pred.get("rejection_reason"),
                        "protocol": proto,
                        "duration": float(row.get("Duration", row.get("flow_duration", 0.0))),
                        "rate": float(row.get("Rate", 0.0)),
                        "features_summary": {
                            "duration": float(row.get("Duration", row.get("flow_duration", 0.0))),
                            "rate": float(row.get("Rate", 0.0)),
                            "protocol": proto,
                            "tot_sum": float(row.get("Tot sum", 0.0)),
                            "avg_packet_size": float(row.get("AVG", 0.0)),
                        }
                    })

            total_samples += len(chunk)

        prediction_summary = {
            "total_samples": total_samples,
            "normal_count": normal_count,
            "known_attack_count": known_attack_count,
            "potential_unknown_count": potential_unknown_count,
            "unavailable_count": 0,
            "attacks": attacks_counter,
        }

        analysis_id = f"anl-{uuid.uuid4().hex[:8]}"
        async with get_db_session() as db:
            await save_analysis_record(
                db=db,
                analysis_id=analysis_id,
                dataset_id=dataset_id,
                model_id=current_model_info.model_id,
                prediction_summary=prediction_summary,
            )
            if flow_records:
                await save_flow_predictions_db(
                    db=db,
                    analysis_id=analysis_id,
                    flow_predictions=flow_records
                )

        logger.info(
            f"Analysis complete: {analysis_id}. Processed {total_samples} samples. "
            f"Normal: {normal_count}, Attacks: {known_attack_count}, Unknown Rejections: {potential_unknown_count}"
        )
        return analysis_id

    except HTTPException as he:
        raise he
    except Exception as e:
        logger.error(f"Error during prediction analysis for dataset {dataset_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Inference error: {e}",
        )

async def get_analysis_result_by_id(analysis_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieves analysis summary, metadata, and flow records.
    """
    async with get_db_session() as db:
        try:
            analysis_record = await get_analysis_by_id_db(db, analysis_id)
            if not analysis_record:
                return None

            dataset_info = await get_dataset_by_id_db(db, analysis_record.dataset_id)
            dataset_summary = {
                "dataset_id": analysis_record.dataset_id,
                "filename": dataset_info.filename if dataset_info else "N/A",
                "row_count": dataset_info.row_count if dataset_info else 0,
            }

            model_db = await get_model_by_id_db(db, analysis_record.model_id)
            model_info_dict = {
                "model_id": model_db.id if model_db else analysis_record.model_id,
                "name": model_db.name if model_db else "IoT Sentinel MLP",
                "version": model_db.version if model_db else "1.0",
                "task": model_db.task if model_db else "classification",
                "availability": model_db.availability if model_db else "available",
            }

            # Fetch first 50 flow predictions for instant inline display
            flows, _ = await get_flow_predictions_db(db, analysis_id, skip=0, limit=50)
            flows_list = []
            for f in flows:
                feat = f.features_summary or {}
                flows_list.append({
                    "flow_id": f.flow_id,
                    "flow_index": f.flow_index,
                    "prediction": f.prediction,
                    "category": f.category,
                    "status": f.status,
                    "confidence": f.confidence,
                    "confidence_score": f.confidence,
                    "reconstruction_error": f.reconstruction_error,
                    "rejection_reason": f.rejection_reason,
                    "protocol": feat.get("protocol", "TCP"),
                    "duration": feat.get("duration", 0.0),
                    "rate": feat.get("rate", 0.0),
                    "timestamp": f.created_at.isoformat() if f.created_at else None,
                })

            return {
                "analysis_id": analysis_record.id,
                "dataset_summary": dataset_summary,
                "model_info": model_info_dict,
                "prediction_summary": analysis_record.prediction_summary,
                "predictions": flows_list,
                "timestamp": analysis_record.timestamp.isoformat() if analysis_record.timestamp else None,
            }
        except Exception as e:
            logger.error(f"Error retrieving analysis result for ID {analysis_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"An error occurred while retrieving analysis results: {e}",
            )

async def get_analysis_flows(
    analysis_id: str,
    skip: int = 0,
    limit: int = 50,
    category: Optional[str] = None
) -> FlowPredictionListResponse:
    """Retrieves paginated flow-level prediction records for an analysis."""
    async with get_db_session() as db:
        items, total = await get_flow_predictions_db(db, analysis_id, skip=skip, limit=limit, category=category)
        flow_items = []
        for f in items:
            feat = f.features_summary or {}
            flow_items.append(
                FlowPredictionItem(
                    flow_id=f.flow_id,
                    flow_index=f.flow_index,
                    prediction=f.prediction,
                    category=f.category,
                    status=f.status,
                    confidence=f.confidence,
                    reconstruction_error=f.reconstruction_error,
                    rejection_reason=f.rejection_reason,
                    protocol=feat.get("protocol", "TCP"),
                    duration=feat.get("duration", 0.0),
                    rate=feat.get("rate", 0.0),
                    features_summary=feat,
                    timestamp=f.created_at.isoformat() if f.created_at else None,
                )
            )
        return FlowPredictionListResponse(
            items=flow_items,
            total=total,
            skip=skip,
            limit=limit,
        )
