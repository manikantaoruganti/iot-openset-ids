import logging
from typing import Dict, Any, Optional

from app.db.session import get_db_session
from app.db.repository import (
    get_analysis_by_id_db,
    get_dataset_by_id_db,
    get_model_by_id_db,
)
from app.schemas.report import ReportResponse
from app.schemas.common import ErrorResponse # For potential error responses

logger = logging.getLogger(__name__)

async def get_report_for_analysis(analysis_id: str) -> Optional[ReportResponse]:
    """
    Generates a structured report for a given analysis ID.
    """
    async with get_db_session() as db:
        analysis_record = await get_analysis_by_id_db(db, analysis_id)
        
        if not analysis_record:
            return None # Analysis not found

        # Fetch related dataset and model information
        dataset = await get_dataset_by_id_db(db, analysis_record.dataset_id)
        model = await get_model_by_id_db(db, analysis_record.model_id)

        if not dataset or not model:
            # This indicates a data integrity issue (orphaned analysis record)
            logger.error(f"Data integrity issue: Analysis {analysis_id} references missing dataset or model.")
            # Depending on requirements, could return an error or partial report
            # For now, return None to indicate report cannot be generated
            return None

        # Prepare dataset summary
        dataset_summary = {
            "dataset_id": dataset.id,
            "filename": dataset.filename,
            "row_count": dataset.row_count,
            "column_count": dataset.column_count,
            "columns": dataset.columns,
            "missing_values": dataset.missing_values_summary,
        }

        # Prepare model metadata
        model_metadata = {
            "model_id": model.id,
            "name": model.name,
            "version": model.version,
            "task": model.task,
            "trained_at": model.trained_at.isoformat() if model.trained_at else None,
            "metadata": model.model_metadata,
        }

        # Prepare prediction summary (directly from analysis record)
        prediction_summary = analysis_record.prediction_summary

        # Separate unlabeled inference statistics from labeled classification evaluation metrics
        inference_statistics: Dict[str, Any] = {}
        if prediction_summary:
            total_samples = int(prediction_summary.get("total_samples", 0) or 0)
            normal_count = int(prediction_summary.get("normal_count", 0) or 0)
            known_attack_count = int(prediction_summary.get("known_attack_count", 0) or 0)
            potential_unknown_count = int(prediction_summary.get("potential_unknown_count", 0) or 0)

            inference_statistics = {
                "total_flows_analyzed": total_samples,
                "normal_flows": normal_count,
                "known_attack_flows": known_attack_count,
                "rejected_unknown_flows": potential_unknown_count,
                "normal_share_percent": round((normal_count / total_samples) * 100, 2) if total_samples > 0 else 0.0,
                "known_attack_share_percent": round((known_attack_count / total_samples) * 100, 2) if total_samples > 0 else 0.0,
                "unknown_rejection_rate_percent": round((potential_unknown_count / total_samples) * 100, 2) if total_samples > 0 else 0.0,
            }

        # Populate evaluation_metrics ONLY from genuine labeled evaluation results (never fabricate accuracy from unlabeled counts)
        from app.ml.model_loader import ModelLoader
        model_meta_dict = model.model_metadata if isinstance(model.model_metadata, dict) else {}
        real_metrics, _ = ModelLoader.load_real_evaluation_artifacts(
            model_meta_dict.get("model_dir"),
            model_meta_dict,
        )
        if real_metrics:
            evaluation_metrics = {
                "evaluation_status": "evaluated_offline",
                "note": "Classification and open-set rejection metrics computed from labeled offline test evaluation.",
                **real_metrics,
            }
        else:
            evaluation_metrics = {
                "evaluation_status": "unlabeled_inference_only",
                "note": "Ground-truth labels were not evaluated for this unlabeled inference run; see inference_statistics for prediction counts.",
            }

        report = ReportResponse(
            analysis_id=analysis_record.id,
            dataset_summary=dataset_summary,
            model_metadata=model_metadata,
            prediction_summary=prediction_summary,
            inference_statistics=inference_statistics,
            evaluation_metrics=evaluation_metrics,
            timestamp=analysis_record.timestamp.isoformat() if analysis_record.timestamp else None,
        )
        
        return report
