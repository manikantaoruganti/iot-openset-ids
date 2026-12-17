import logging
import os
import json
import uuid
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional, Tuple

import pandas as pd
from sqlalchemy import select, func, update, delete, or_, and_
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.base import Base
from app.db.models import Dataset, Model, Analysis, FlowPrediction
from app.schemas.dataset import DatasetInfo, MissingValueSummary
from app.schemas.analytics import AnalyticsOverviewResponse, AttackDistributionItem, AnalysisHistoryItem
from app.schemas.model import ModelInfo
from app.schemas.report import ReportResponse
from app.core.config import settings
from app.ml.model_loader import ModelLoader # Assuming ModelLoader is available

logger = logging.getLogger(__name__)

# --- Dataset Repository ---

async def save_dataset_metadata(
    db: AsyncSession,
    dataset_id: str,
    filename: str,
    storage_path: str,
    metadata: Dict[str, Any]
) -> Dataset:
    """Saves dataset metadata to the database."""
    new_dataset = Dataset(
        id=dataset_id,
        filename=filename,
        storage_path=storage_path,
        row_count=metadata.get("row_count", 0),
        column_count=metadata.get("column_count", 0),
        columns=metadata.get("columns", []),
        missing_values_summary=metadata.get("missing_values", []),
        created_at=datetime.now(timezone.utc),
    )
    db.add(new_dataset)
    await db.commit()
    await db.refresh(new_dataset)
    logger.info(f"Dataset metadata saved for ID: {dataset_id}")
    return new_dataset

async def get_dataset_by_id_db(db: AsyncSession, dataset_id: str) -> Optional[Dataset]:
    """Retrieves dataset metadata from the database by ID."""
    stmt = select(Dataset).where(Dataset.id == dataset_id)
    result = await db.execute(stmt)
    dataset = result.scalar_one_or_none()
    return dataset

async def list_datasets_db(db: AsyncSession, skip: int = 0, limit: int = 10) -> List[Dataset]:
    """Retrieves a list of datasets from the database with pagination."""
    stmt = select(Dataset).order_by(Dataset.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    datasets = result.scalars().all()
    return datasets

async def count_datasets_db(db: AsyncSession) -> int:
    """Counts the total number of datasets in the database."""
    stmt = select(func.count(Dataset.id))
    result = await db.execute(stmt)
    return result.scalar_one()

async def delete_dataset_db(db: AsyncSession, dataset_id: str) -> bool:
    """Deletes a dataset and its associated files from the database and storage."""
    # First, get the dataset to retrieve its storage path
    dataset = await get_dataset_by_id_db(db, dataset_id)
    if not dataset:
        return False

    # Delete associated flow predictions and analyses explicitly due to foreign key constraints
    analysis_ids_res = await db.execute(select(Analysis.id).where(Analysis.dataset_id == dataset_id))
    analysis_ids = [r[0] for r in analysis_ids_res.all()]
    if analysis_ids:
        await db.execute(delete(FlowPrediction).where(FlowPrediction.analysis_id.in_(analysis_ids)))
        await db.execute(delete(Analysis).where(Analysis.id.in_(analysis_ids)))

    # Delete the dataset record
    stmt_delete_dataset = delete(Dataset).where(Dataset.id == dataset_id)
    result = await db.execute(stmt_delete_dataset)

    if result.rowcount == 0:
        return False # No dataset found to delete

    # Delete the file from storage
    file_path = os.path.join(settings.UPLOAD_FOLDER, dataset.storage_path)
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
            logger.info(f"Deleted dataset file: {file_path}")
        except OSError as e:
            logger.error(f"Error deleting file {file_path}: {e}")
            # Decide if this should be a critical error or just logged
            # For now, we proceed with DB commit but log the file deletion error
    else:
        logger.warning(f"Dataset file not found at expected path: {file_path}")

    await db.commit()
    logger.info(f"Dataset metadata deleted for ID: {dataset_id}")
    return True

# --- Model Repository ---

async def save_model_metadata(db: AsyncSession, model_data: ModelInfo) -> Model:
    """Saves model metadata to the database."""
    trained_dt = None
    if model_data.trained_at:
        if isinstance(model_data.trained_at, datetime):
            trained_dt = model_data.trained_at
        elif isinstance(model_data.trained_at, str):
            try:
                trained_dt = datetime.fromisoformat(model_data.trained_at.replace("Z", "+00:00"))
            except Exception:
                trained_dt = None

    # Check if a model with the same name and version already exists
    existing_model = await get_model_by_name_version_db(db, model_data.name, model_data.version)
    if existing_model:
        logger.warning(f"Model {model_data.name} v{model_data.version} already exists. Updating.")
        # Update existing model
        for key, value in model_data.model_dump(exclude={"model_id", "created_at"}).items():
            attr = "model_metadata" if key == "metadata" else key
            if attr == "trained_at":
                value = trained_dt
            if hasattr(existing_model, attr):
                setattr(existing_model, attr, value)
        db.add(existing_model)
        await db.commit()
        await db.refresh(existing_model)
        return existing_model
    else:
        # Create new model
        new_model = Model(
            id=model_data.model_id or str(uuid.uuid4()), # Use provided ID or generate new
            name=model_data.name,
            version=model_data.version,
            description=model_data.description,
            task=model_data.task,
            supported_input_format=model_data.supported_input_format,
            availability=model_data.availability,
            model_metadata=model_data.metadata,
            trained_at=trained_dt,
            created_at=datetime.now(timezone.utc),
        )
        db.add(new_model)
        await db.commit()
        await db.refresh(new_model)
        logger.info(f"Model metadata saved for ID: {new_model.id} ({new_model.name} v{new_model.version})")
        return new_model

async def get_model_by_id_db(db: AsyncSession, model_id: str) -> Optional[Model]:
    """Retrieves model metadata from the database by ID."""
    stmt = select(Model).where(Model.id == model_id)
    result = await db.execute(stmt)
    model = result.scalar_one_or_none()
    return model

async def get_model_by_name_version_db(db: AsyncSession, name: str, version: str) -> Optional[Model]:
    """Retrieves model metadata from the database by name and version."""
    stmt = select(Model).where(Model.name == name, Model.version == version)
    result = await db.execute(stmt)
    model = result.scalar_one_or_none()
    return model

async def list_models_db(db: AsyncSession) -> List[Model]:
    """Retrieves all models from the database."""
    stmt = select(Model).order_by(Model.name, Model.version)
    result = await db.execute(stmt)
    models = result.scalars().all()
    return models

async def update_model_availability_db(db: AsyncSession, model_id: str, availability: str) -> bool:
    """Updates the availability status of a model."""
    stmt = update(Model).where(Model.id == model_id).values(availability=availability)
    result = await db.execute(stmt)
    await db.commit()
    return result.rowcount > 0

# --- Analysis Repository ---

FINISHED_ANALYSIS_STATUSES = ("completed", "partially_completed")


def _compute_progress_percent(processed_rows: int, total_rows: Optional[int], status: str) -> float:
    if status == "completed":
        if total_rows and total_rows > 0:
            return min(100.0, round((processed_rows / total_rows) * 100.0, 2))
        return 100.0
    if total_rows and total_rows > 0:
        return min(100.0, round((processed_rows / total_rows) * 100.0, 2))
    return 0.0


async def save_analysis_record(
    db: AsyncSession,
    analysis_id: str,
    dataset_id: str,
    model_id: str,
    prediction_summary: Dict[str, Any],
    status: str = "completed",
    total_rows: Optional[int] = None,
    processed_rows: Optional[int] = None,
    failed_rows: int = 0,
    error_message: Optional[str] = None,
    started_at: Optional[datetime] = None,
    completed_at: Optional[datetime] = None,
) -> Analysis:
    """Saves a record of an analysis to the database."""
    now = datetime.now(timezone.utc)
    if processed_rows is None:
        processed_rows = int((prediction_summary or {}).get("total_samples", 0) or 0)
    new_analysis = Analysis(
        id=analysis_id,
        dataset_id=dataset_id,
        model_id=model_id,
        timestamp=now,
        status=status,
        total_rows=total_rows,
        processed_rows=processed_rows,
        failed_rows=failed_rows,
        error_message=error_message,
        started_at=started_at,
        completed_at=completed_at,
        updated_at=now,
        prediction_summary=prediction_summary,
    )
    db.add(new_analysis)
    await db.commit()
    await db.refresh(new_analysis)
    logger.info(f"Analysis record saved for ID: {analysis_id} (status={status})")
    return new_analysis


async def update_analysis_progress_db(
    db: AsyncSession,
    analysis_id: str,
    *,
    status: Optional[str] = None,
    total_rows: Optional[int] = None,
    processed_rows: Optional[int] = None,
    failed_rows: Optional[int] = None,
    error_message: Optional[str] = None,
    prediction_summary: Optional[Dict[str, Any]] = None,
    started_at: Optional[datetime] = None,
    completed_at: Optional[datetime] = None,
) -> bool:
    """Atomically updates analysis progress, summary, and lifecycle status."""
    values: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc)}
    if status is not None:
        values["status"] = status
    if total_rows is not None:
        values["total_rows"] = total_rows
    if processed_rows is not None:
        values["processed_rows"] = processed_rows
    if failed_rows is not None:
        values["failed_rows"] = failed_rows
    if error_message is not None:
        values["error_message"] = error_message
    if prediction_summary is not None:
        values["prediction_summary"] = prediction_summary
    if started_at is not None:
        values["started_at"] = started_at
    if completed_at is not None:
        values["completed_at"] = completed_at

    stmt = update(Analysis).where(Analysis.id == analysis_id).values(**values)
    res = await db.execute(stmt)
    await db.commit()
    return res.rowcount > 0


async def mark_interrupted_analyses_db(
    db: AsyncSession,
    reason: str = "Server restarted before analysis completed.",
) -> int:
    """
    Marks any unfinished ('queued' or 'processing') analyses left from an interrupted
    runtime as 'partially_completed' (if rows were saved) or 'failed' (if 0 rows saved).
    Never converts unfinished jobs into 'completed'.
    """
    stmt = select(Analysis).where(Analysis.status.in_(["queued", "processing"]))
    res = await db.execute(stmt)
    unfinished = res.scalars().all()
    if not unfinished:
        return 0

    now = datetime.now(timezone.utc)
    updated_count = 0
    for anl in unfinished:
        processed = int(anl.processed_rows or 0)
        new_status = "partially_completed" if processed > 0 else "failed"
        existing_err = f"{anl.error_message}; {reason}" if anl.error_message else reason
        anl.status = new_status
        anl.error_message = existing_err
        anl.completed_at = now
        anl.updated_at = now
        updated_count += 1

    await db.commit()
    logger.warning(f"Marked {updated_count} unfinished analysis job(s) as interrupted ({reason}).")
    return updated_count


async def get_analysis_by_id_db(db: AsyncSession, analysis_id: str) -> Optional[Analysis]:
    """Retrieves an analysis record by its ID."""
    stmt = (
        select(Analysis)
        .options(selectinload(Analysis.dataset), selectinload(Analysis.model))
        .where(Analysis.id == analysis_id)
    )
    result = await db.execute(stmt)
    analysis = result.scalar_one_or_none()
    return analysis


async def get_max_persisted_flow_index_db(db: AsyncSession, analysis_id: str) -> int:
    """Returns the highest persisted flow_index for an analysis (0 if none)."""
    stmt = select(func.coalesce(func.max(FlowPrediction.flow_index), 0)).where(
        FlowPrediction.analysis_id == analysis_id
    )
    res = await db.execute(stmt)
    return int(res.scalar_one() or 0)


async def save_flow_predictions_db(
    db: AsyncSession,
    analysis_id: str,
    flow_predictions: List[Dict[str, Any]],
    batch_size: int = 50,
):
    """
    Idempotently persists flow-level prediction records in bounded sub-batches
    using ON CONFLICT DO NOTHING on (analysis_id, flow_index) to prevent duplicates on retry.
    """
    if not flow_predictions:
        return

    now = datetime.now(timezone.utc)
    rows = []
    for fp in flow_predictions:
        feat = fp.get("features_summary", {}) or {}
        proto = fp.get("protocol") or feat.get("protocol", "OTHER")
        dur = fp.get("duration") if fp.get("duration") is not None else feat.get("duration", 0.0)
        rate = fp.get("rate") if fp.get("rate") is not None else feat.get("rate", 0.0)
        rows.append(
            {
                "analysis_id": analysis_id,
                "flow_index": int(fp.get("flow_index", 0)),
                "flow_id": fp.get("flow_id", f"FLW-{fp.get('flow_index', 0)}"),
                "prediction": fp.get("prediction", "Unknown"),
                "category": fp.get("category", "unknown"),
                "status": fp.get("status", "Unknown"),
                "confidence": float(fp.get("confidence", 0.0)),
                "reconstruction_error": fp.get("reconstruction_error"),
                "rejection_reason": fp.get("rejection_reason"),
                "protocol": str(proto),
                "duration": float(dur or 0.0),
                "rate": float(rate or 0.0),
                "features_summary": feat,
                "created_at": now,
            }
        )

    dialect_name = db.bind.dialect.name if db.bind is not None else "sqlite"
    for start in range(0, len(rows), batch_size):
        sub_batch = rows[start : start + batch_size]
        if dialect_name == "sqlite":
            stmt = (
                sqlite_insert(FlowPrediction)
                .values(sub_batch)
                .on_conflict_do_nothing(index_elements=["analysis_id", "flow_index"])
            )
            await db.execute(stmt)
        else:
            db.add_all([FlowPrediction(**item) for item in sub_batch])

    await db.commit()
    logger.debug(f"Persisted {len(rows)} flow prediction records for analysis {analysis_id}")


ALLOWED_FLOW_SORT_FIELDS = {
    "flow_index": FlowPrediction.flow_index,
    "confidence": FlowPrediction.confidence,
    "reconstruction_error": FlowPrediction.reconstruction_error,
    "duration": FlowPrediction.duration,
    "rate": FlowPrediction.rate,
    "prediction": FlowPrediction.prediction,
    "category": FlowPrediction.category,
    "protocol": FlowPrediction.protocol,
    "created_at": FlowPrediction.created_at,
}


async def get_flow_predictions_db(
    db: AsyncSession,
    analysis_id: str,
    skip: int = 0,
    limit: int = 50,
    category: Optional[str] = None,
    attack_type: Optional[str] = None,
    protocol: Optional[str] = None,
    min_confidence: Optional[float] = None,
    max_confidence: Optional[float] = None,
    search: Optional[str] = None,
    sort_by: str = "flow_index",
    sort_order: str = "asc",
) -> Tuple[List[FlowPrediction], int]:
    """Retrieves paginated, filtered, searched, and sorted flow prediction records for an analysis."""
    filters = [FlowPrediction.analysis_id == analysis_id]

    if category and category != "ALL":
        filters.append(FlowPrediction.category == category)

    if attack_type and attack_type != "ALL":
        filters.append(FlowPrediction.prediction == attack_type)

    if protocol and protocol != "ALL":
        filters.append(func.upper(FlowPrediction.protocol) == protocol.strip().upper())

    if min_confidence is not None:
        filters.append(FlowPrediction.confidence >= float(min_confidence))

    if max_confidence is not None:
        filters.append(FlowPrediction.confidence <= float(max_confidence))

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                FlowPrediction.flow_id.ilike(pattern),
                FlowPrediction.prediction.ilike(pattern),
                FlowPrediction.protocol.ilike(pattern),
                FlowPrediction.status.ilike(pattern),
                FlowPrediction.rejection_reason.ilike(pattern),
            )
        )

    where_clause = and_(*filters)
    count_query = select(func.count(FlowPrediction.id)).where(where_clause)
    count_res = await db.execute(count_query)
    total = int(count_res.scalar_one() or 0)

    sort_col = ALLOWED_FLOW_SORT_FIELDS.get(sort_by, FlowPrediction.flow_index)
    is_desc = str(sort_order).lower() == "desc"
    primary_order = sort_col.desc() if is_desc else sort_col.asc()
    # Deterministic tie-breaker guarantees stable pagination across pages
    order_clauses = [primary_order]
    if sort_col is not FlowPrediction.flow_index:
        order_clauses.append(FlowPrediction.flow_index.asc())

    query = (
        select(FlowPrediction)
        .where(where_clause)
        .order_by(*order_clauses)
        .offset(skip)
        .limit(limit)
    )
    res = await db.execute(query)
    items = res.scalars().all()
    return items, total


async def get_flow_prediction_by_flow_id_db(
    db: AsyncSession,
    analysis_id: str,
    flow_id: str,
) -> Optional[FlowPrediction]:
    """Retrieves a single persisted flow record by analysis_id and flow_id."""
    stmt = select(FlowPrediction).where(
        FlowPrediction.analysis_id == analysis_id,
        FlowPrediction.flow_id == flow_id,
    )
    res = await db.execute(stmt)
    return res.scalar_one_or_none()


def _non_mock_analysis_filter(exclude_mock: bool):
    if exclude_mock:
        return ~Analysis.model_id.like("mock-%")
    return True


async def get_analysis_history_db(
    db: AsyncSession,
    limit: int = 10,
    exclude_mock: bool = False,
) -> List[AnalysisHistoryItem]:
    """Retrieves recent analysis history without mixing mock and real inference data."""
    stmt = (
        select(
            Analysis.id,
            Analysis.dataset_id,
            Dataset.filename,
            Analysis.model_id,
            Model.version,
            Analysis.status,
            Analysis.total_rows,
            Analysis.processed_rows,
            Analysis.failed_rows,
            Analysis.error_message,
            Analysis.prediction_summary,
            Analysis.timestamp,
        )
        .outerjoin(Dataset, Analysis.dataset_id == Dataset.id)
        .outerjoin(Model, Analysis.model_id == Model.id)
        .where(_non_mock_analysis_filter(exclude_mock))
        .order_by(Analysis.timestamp.desc())
        .limit(limit)
    )
    result = await db.execute(stmt)
    history_records = []
    for row in result.all():
        (
            analysis_id,
            dataset_id,
            dataset_filename,
            model_id,
            model_version,
            status,
            total_rows,
            processed_rows,
            failed_rows,
            error_message,
            summary,
            timestamp,
        ) = row
        if isinstance(summary, str):
            try:
                summary = json.loads(summary)
            except Exception:
                summary = {}
        if not isinstance(summary, dict):
            summary = {}

        potential_unknown = summary.get("potential_unknown_count", 0) or 0
        known_attacks_count = summary.get("known_attack_count", 0) or 0

        if potential_unknown > known_attacks_count and potential_unknown > 0:
            prediction_category = "potential_unknown_attack"
        elif known_attacks_count >= potential_unknown and known_attacks_count > 0:
            prediction_category = "known_attack"
        else:
            prediction_category = "normal"

        total_flows = summary.get("total_samples", 0) or 0
        known_attacks = summary.get("known_attack_count", 0) or 0
        unseen_rejected = summary.get("potential_unknown_count", 0) or 0
        normal_flows = summary.get("normal_count", 0) or 0
        proc_rows = processed_rows if processed_rows is not None else total_flows
        status_str = status or "completed"

        history_records.append(
            AnalysisHistoryItem(
                analysis_id=analysis_id,
                dataset_id=dataset_id,
                dataset_filename=dataset_filename or "Unknown Dataset",
                model_id=model_id,
                model_version=model_version or "1.0",
                status=status_str,
                prediction_category=prediction_category,
                total_flows=total_flows,
                total_rows=total_rows,
                processed_rows=proc_rows,
                failed_rows=failed_rows or 0,
                progress_percent=_compute_progress_percent(proc_rows, total_rows, status_str),
                error_message=error_message,
                known_attacks=known_attacks,
                unseen_rejected=unseen_rejected,
                normal_flows=normal_flows,
                timestamp=timestamp.isoformat() if timestamp else None,
            )
        )
    return history_records


async def count_analyses_db(db: AsyncSession, exclude_mock: bool = False) -> int:
    """Counts the total number of analyses."""
    stmt = select(func.count(Analysis.id)).where(_non_mock_analysis_filter(exclude_mock))
    result = await db.execute(stmt)
    return int(result.scalar_one() or 0)


async def get_analysis_status_counts_db(db: AsyncSession, exclude_mock: bool = False) -> Dict[str, int]:
    """Counts analyses grouped by lifecycle status."""
    stmt = (
        select(Analysis.status, func.count(Analysis.id))
        .where(_non_mock_analysis_filter(exclude_mock))
        .group_by(Analysis.status)
    )
    res = await db.execute(stmt)
    counts = {
        "completed": 0,
        "partially_completed": 0,
        "in_progress": 0,
        "failed": 0,
    }
    for st, cnt in res.all():
        cnt_int = int(cnt or 0)
        if st == "completed":
            counts["completed"] += cnt_int
        elif st == "partially_completed":
            counts["partially_completed"] += cnt_int
        elif st in ("queued", "processing"):
            counts["in_progress"] += cnt_int
        elif st == "failed":
            counts["failed"] += cnt_int
    return counts


async def get_model_usage_counts_db(db: AsyncSession, exclude_mock: bool = False) -> Dict[str, int]:
    """Counts finished/partial analyses grouped by model_id."""
    stmt = (
        select(Analysis.model_id, func.count(Analysis.id))
        .where(
            _non_mock_analysis_filter(exclude_mock),
            Analysis.status.in_(FINISHED_ANALYSIS_STATUSES),
        )
        .group_by(Analysis.model_id)
    )
    res = await db.execute(stmt)
    return {str(model_id): int(cnt or 0) for model_id, cnt in res.all() if model_id}


async def get_dataset_by_filename_db(db: AsyncSession, filename: str) -> Optional[Dataset]:
    """Retrieves dataset metadata from the database by filename."""
    stmt = select(Dataset).where(Dataset.filename == filename)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def count_predictions_by_category_db(db: AsyncSession, exclude_mock: bool = False) -> Dict[str, int]:
    """
    Aggregates flow counts grouped by category across completed/partially_completed analyses.
    Uses persisted FlowPrediction rows when available and falls back to persisted summary
    for legacy records created without flow_predictions rows.
    """
    stmt = select(Analysis.id, Analysis.prediction_summary).where(
        _non_mock_analysis_filter(exclude_mock),
        Analysis.status.in_(FINISHED_ANALYSIS_STATUSES),
    )
    result = await db.execute(stmt)
    analyses_rows = result.all()
    if not analyses_rows:
        return {"normal_count": 0, "known_attack_count": 0, "potential_unknown_count": 0}

    analysis_ids = [r[0] for r in analyses_rows]
    flow_counts_stmt = (
        select(FlowPrediction.analysis_id, FlowPrediction.category, func.count(FlowPrediction.id))
        .where(FlowPrediction.analysis_id.in_(analysis_ids))
        .group_by(FlowPrediction.analysis_id, FlowPrediction.category)
    )
    flow_res = await db.execute(flow_counts_stmt)
    persisted_by_analysis: Dict[str, Dict[str, int]] = {}
    for anl_id, cat, cnt in flow_res.all():
        bucket = persisted_by_analysis.setdefault(
            anl_id, {"normal": 0, "known_attack": 0, "potential_unknown_attack": 0}
        )
        if cat in bucket:
            bucket[cat] += int(cnt or 0)

    total_counts = {"normal_count": 0, "known_attack_count": 0, "potential_unknown_count": 0}
    for anl_id, summary in analyses_rows:
        if anl_id in persisted_by_analysis:
            b = persisted_by_analysis[anl_id]
            total_counts["normal_count"] += b["normal"]
            total_counts["known_attack_count"] += b["known_attack"]
            total_counts["potential_unknown_count"] += b["potential_unknown_attack"]
        else:
            if isinstance(summary, str):
                try:
                    summary = json.loads(summary)
                except Exception:
                    summary = {}
            if summary and isinstance(summary, dict):
                total_counts["normal_count"] += summary.get("normal_count", 0) or 0
                total_counts["known_attack_count"] += summary.get("known_attack_count", 0) or 0
                total_counts["potential_unknown_count"] += summary.get("potential_unknown_count", 0) or 0

    return total_counts


async def get_attack_distribution_db(
    db: AsyncSession,
    exclude_mock: bool = False,
) -> Tuple[List[AttackDistributionItem], int]:
    """Aggregates counts for known attacks across completed/partially_completed analyses."""
    stmt = select(Analysis.id, Analysis.prediction_summary).where(
        _non_mock_analysis_filter(exclude_mock),
        Analysis.status.in_(FINISHED_ANALYSIS_STATUSES),
    )
    result = await db.execute(stmt)
    analyses_rows = result.all()
    if not analyses_rows:
        return [], 0

    analysis_ids = [r[0] for r in analyses_rows]
    flow_attacks_stmt = (
        select(FlowPrediction.analysis_id, FlowPrediction.prediction, func.count(FlowPrediction.id))
        .where(
            FlowPrediction.analysis_id.in_(analysis_ids),
            FlowPrediction.category == "known_attack",
        )
        .group_by(FlowPrediction.analysis_id, FlowPrediction.prediction)
    )
    flow_res = await db.execute(flow_attacks_stmt)
    persisted_attacks_by_analysis: Dict[str, Dict[str, int]] = {}
    for anl_id, pred_label, cnt in flow_res.all():
        bucket = persisted_attacks_by_analysis.setdefault(anl_id, {})
        bucket[pred_label] = bucket.get(pred_label, 0) + int(cnt or 0)

    # Also detect which analyses have ANY persisted flow rows (even if 0 known attacks)
    any_flows_stmt = (
        select(FlowPrediction.analysis_id)
        .where(FlowPrediction.analysis_id.in_(analysis_ids))
        .group_by(FlowPrediction.analysis_id)
    )
    analyses_with_flows = {r[0] for r in (await db.execute(any_flows_stmt)).all()}

    attack_counts: Dict[str, int] = {}
    total_known_attacks = 0

    for anl_id, summary in analyses_rows:
        if anl_id in analyses_with_flows:
            for attack_type, cnt in persisted_attacks_by_analysis.get(anl_id, {}).items():
                attack_counts[attack_type] = attack_counts.get(attack_type, 0) + cnt
                total_known_attacks += cnt
        else:
            if isinstance(summary, str):
                try:
                    summary = json.loads(summary)
                except Exception:
                    summary = {}
            if summary and isinstance(summary, dict):
                known_attacks_detail = summary.get("attacks")
                if known_attacks_detail and isinstance(known_attacks_detail, dict):
                    for attack_type, count in known_attacks_detail.items():
                        attack_counts[attack_type] = attack_counts.get(attack_type, 0) + count
                total_known_attacks += summary.get("known_attack_count", 0) or 0

    distributions = []
    if total_known_attacks > 0:
        for attack_type, count in attack_counts.items():
            distributions.append(
                AttackDistributionItem(
                    attack_type=attack_type,
                    count=count,
                    percentage=round((count / total_known_attacks) * 100, 2) if total_known_attacks else 0,
                )
            )
        distributions.sort(key=lambda x: x.count, reverse=True)

    return distributions, total_known_attacks

# --- Helper to get file path for dataset ---
async def get_dataset_file_path_db(db: AsyncSession, dataset_id: str) -> Optional[str]:
    """Retrieves the storage path of a dataset from the database."""
    dataset = await get_dataset_by_id_db(db, dataset_id)
    if dataset:
        if os.path.isabs(dataset.storage_path):
            return dataset.storage_path
        if os.path.exists(dataset.storage_path):
            return dataset.storage_path
        return os.path.join(settings.UPLOAD_FOLDER, dataset.storage_path)
    return None

# --- Mock Data Insertion (for testing/demonstration) ---
async def insert_mock_data(db: AsyncSession):
    """Inserts mock data for testing analytics and reports."""
    logger.info("Inserting mock data...")

    # Mock Models
    mock_model_1 = Model(id="model-v1.0", name="IoTClassifier", version="1.0", task="classification", availability="available", trained_at=datetime.now(timezone.utc))
    mock_model_2 = Model(id="model-v1.1-anomaly", name="AnomalyDetector", version="1.1", task="anomaly_detection", availability="available", trained_at=datetime.now(timezone.utc))
    db.add_all([mock_model_1, mock_model_2])
    await db.flush() # Flush to get IDs assigned

    # Mock Datasets
    mock_dataset_1 = Dataset(id="dataset-abc", filename="sample_traffic.csv", storage_path="sample_traffic.csv", row_count=1000, column_count=15, columns=[f"feature_{i}" for i in range(15)], missing_values_summary=[], created_at=datetime.now(timezone.utc))
    mock_dataset_2 = Dataset(id="dataset-def", filename="test_network.csv", storage_path="test_network.csv", row_count=500, column_count=15, columns=[f"feature_{i}" for i in range(15)], missing_values_summary=[{"column": "feature_3", "missing_count": 10, "missing_percentage": 2.0}], created_at=datetime.now(timezone.utc) - timedelta(hours=1))
    db.add_all([mock_dataset_1, mock_dataset_2])
    await db.flush()

    # Mock Analyses
    mock_analysis_1 = Analysis(
        id="analysis-001",
        dataset_id=mock_dataset_1.id,
        model_id=mock_model_1.id,
        timestamp=datetime.now(timezone.utc) - timedelta(hours=4),
        prediction_summary={
            "total_samples": 1000,
            "normal_count": 800,
            "known_attack_count": 150,
            "potential_unknown_count": 50,
            "unavailable_count": 0,
            "attacks": {"dos": 100, "probe": 50} # Example detailed counts
        }
    )
    mock_analysis_2 = Analysis(
        id="analysis-002",
        dataset_id=mock_dataset_1.id,
        model_id=mock_model_2.id,
        timestamp=datetime.now(timezone.utc) - timedelta(hours=3),
        prediction_summary={
            "total_samples": 1000,
            "normal_count": 900,
            "known_attack_count": 0,
            "potential_unknown_count": 100,
            "unavailable_count": 0,
            "attacks": {}
        }
    )
    mock_analysis_3 = Analysis(
        id="analysis-003",
        dataset_id=mock_dataset_2.id,
        model_id=mock_model_1.id,
        timestamp=datetime.now(timezone.utc) - timedelta(hours=1),
        prediction_summary={
            "total_samples": 500,
            "normal_count": 450,
            "known_attack_count": 30,
            "potential_unknown_count": 20,
            "unavailable_count": 0,
            "attacks": {"r2l": 30}
        }
    )
    db.add_all([mock_analysis_1, mock_analysis_2, mock_analysis_3])

    await db.commit()
    logger.info("Mock data inserted.")
