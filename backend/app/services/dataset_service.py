import logging
import os
import uuid
import shutil
from typing import Dict, Any, Optional, Tuple, List

import pandas as pd
from fastapi import HTTPException
from starlette.status import HTTP_400_BAD_REQUEST, HTTP_500_INTERNAL_SERVER_ERROR

from app.core.config import settings
from app.db.session import get_db_session
from app.db.repository import (
    save_dataset_metadata,
    get_dataset_by_id_db,
    get_dataset_by_filename_db,
    list_datasets_db,
    count_datasets_db,
    delete_dataset_db,
    get_dataset_file_path_db,
)
from app.schemas.dataset import DatasetInfo, MissingValueSummary, DatasetValidationStatus
from app.db.models import Dataset as DatasetModel

logger = logging.getLogger(__name__)

# Allowed local filenames to prevent arbitrary file access
ALLOWED_LOCAL_FILENAMES = {
    "test_sample.csv",
    "test.csv",
    "validation.csv",
    "train.csv",
}

def resolve_safe_dataset_path(filename: str) -> Optional[str]:
    """Resolves filename against strictly allowed storage and data directories."""
    clean_name = os.path.basename(filename)
    candidates = [
        os.path.join(settings.UPLOAD_FOLDER, clean_name),
        os.path.join(settings.DATA_DIR, clean_name),
        os.path.join("data", clean_name),
        os.path.join("..", "data", clean_name),
        os.path.join("backend", settings.UPLOAD_FOLDER, clean_name),
        os.path.join("/app/dataset_source", clean_name),  # Docker bind mount
        os.path.join("/app/storage/uploads", clean_name),  # Docker uploads volume
    ]
    for c in candidates:
        if os.path.exists(c):
            return os.path.abspath(c)
    return None

async def save_uploaded_file(temp_file_path: str, original_filename: str) -> Tuple[str, str]:
    """
    Moves validated uploaded file to permanent storage and returns (dataset_id, unique_filename).
    """
    dataset_id = str(uuid.uuid4())
    unique_filename = f"{dataset_id}_{os.path.basename(original_filename)}"
    final_storage_path = os.path.join(settings.UPLOAD_FOLDER, unique_filename)

    try:
        os.makedirs(settings.UPLOAD_FOLDER, exist_ok=True)
        shutil.move(temp_file_path, final_storage_path)
        logger.info(f"File moved to: {final_storage_path}")
        return dataset_id, unique_filename
    except Exception as e:
        logger.error(f"Failed to move temporary file {temp_file_path} to {final_storage_path}: {e}")
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save uploaded file: {e}",
        )

async def validate_csv_file(file_path: str) -> DatasetValidationStatus:
    """Validates CSV format using a fast header inspection without loading full file into memory."""
    try:
        if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
            return DatasetValidationStatus(is_valid=False, status="empty", error_message="The uploaded CSV file is empty.")

        df_head = pd.read_csv(file_path, nrows=50)
        if df_head.empty:
            return DatasetValidationStatus(is_valid=False, status="empty", error_message="CSV contains no records.")

        if not all(isinstance(col, str) for col in df_head.columns):
            return DatasetValidationStatus(is_valid=False, status="malformed", error_message="CSV contains invalid column headers.")

        return DatasetValidationStatus(is_valid=True, status="valid")

    except pd.errors.EmptyDataError:
        return DatasetValidationStatus(is_valid=False, status="empty", error_message="CSV file contains no data.")
    except pd.errors.ParserError as e:
        return DatasetValidationStatus(is_valid=False, status="malformed", error_message=f"CSV parsing error: {e}")
    except Exception as e:
        logger.error(f"Unexpected error during CSV validation: {e}")
        return DatasetValidationStatus(is_valid=False, status="error", error_message=str(e))

async def get_dataset_metadata(file_path: str, max_check_rows: int = 10000) -> Dict[str, Any]:
    """
    Extracts column names, row counts, and missing value summary using chunked/buffered scanning.
    Never loads multi-GB files completely into memory.
    """
    try:
        df_head = pd.read_csv(file_path, nrows=max_check_rows)
        columns = list(df_head.columns)
        column_count = len(columns)

        if len(df_head) < max_check_rows:
            row_count = len(df_head)
        else:
            # Fast line count via binary buffering for large files
            line_count = 0
            ends_with_newline = True
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b''):
                    line_count += chunk.count(b'\n')
                    if chunk:
                        ends_with_newline = chunk.endswith(b'\n')
            if not ends_with_newline:
                line_count += 1
            row_count = max(0, line_count - 1)

        missing_values_summary = []
        for col in columns:
            null_count = int(df_head[col].isnull().sum())
            if null_count > 0:
                missing_values_summary.append({
                    "column": col,
                    "missing_count": null_count,
                    "missing_percentage": round((null_count / len(df_head)) * 100, 2)
                })

        return {
            "row_count": row_count,
            "column_count": column_count,
            "columns": columns,
            "missing_values": missing_values_summary,
        }
    except Exception as e:
        logger.error(f"Error getting dataset metadata for {file_path}: {e}")
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Could not extract metadata from dataset: {e}",
        )

async def create_dataset_entry(
    dataset_id: str,
    filename: str,
    storage_path: str,
    metadata: Dict[str, Any]
) -> DatasetInfo:
    """Creates a dataset entry in the database."""
    async with get_db_session() as db:
        try:
            dataset_model = await save_dataset_metadata(
                db=db,
                dataset_id=dataset_id,
                filename=filename,
                storage_path=storage_path,
                metadata=metadata
            )
            return DatasetInfo(
                dataset_id=dataset_model.id,
                filename=dataset_model.filename,
                row_count=dataset_model.row_count,
                column_count=dataset_model.column_count,
                columns=dataset_model.columns,
                missing_values=[
                    MissingValueSummary(**mv) for mv in dataset_model.missing_values_summary
                ],
                created_at=dataset_model.created_at.isoformat() if dataset_model.created_at else None,
            )
        except Exception as e:
            logger.error(f"Database error saving dataset metadata for {filename}: {e}")
            raise HTTPException(
                status_code=HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to save dataset metadata to database: {e}",
            )

async def register_local_dataset(filename: str, split_name: str = "test") -> DatasetInfo:
    """
    Safely registers an existing local dataset file into the database
    without requiring a multi-gigabyte browser upload.
    """
    clean_name = os.path.basename(filename)
    if clean_name not in ALLOWED_LOCAL_FILENAMES:
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST,
            detail=f"Filename '{clean_name}' is not in the allowed local datasets list: {sorted(list(ALLOWED_LOCAL_FILENAMES))}",
        )

    resolved_path = resolve_safe_dataset_path(clean_name)
    if not resolved_path or not os.path.exists(resolved_path):
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST,
            detail=f"Dataset file '{clean_name}' was not found in data/ or storage/uploads/ directories.",
        )

    # Check if already registered
    async with get_db_session() as db:
        existing = await get_dataset_by_filename_db(db, clean_name)
        if existing:
            logger.info(f"Local dataset '{clean_name}' already registered with ID {existing.id}")
            return DatasetInfo(
                dataset_id=existing.id,
                filename=existing.filename,
                row_count=existing.row_count,
                column_count=existing.column_count,
                columns=existing.columns,
                missing_values=[MissingValueSummary(**mv) for mv in existing.missing_values_summary],
                created_at=existing.created_at.isoformat() if existing.created_at else None,
            )

    # Extract metadata safely
    metadata = await get_dataset_metadata(resolved_path)
    dataset_id = str(uuid.uuid4())
    dataset_info = await create_dataset_entry(
        dataset_id=dataset_id,
        filename=clean_name,
        storage_path=resolved_path,
        metadata=metadata
    )
    logger.info(f"Registered local dataset: {clean_name} (ID: {dataset_id}, {metadata['row_count']} rows)")
    return dataset_info

async def auto_register_datasets():
    """Auto-registers default evaluation and test datasets on startup if available."""
    to_register = ["train.csv", "validation.csv", "test.csv", "test_sample.csv"]
    for fname in to_register:
        try:
            path = resolve_safe_dataset_path(fname)
            if path and os.path.exists(path):
                await register_local_dataset(fname)
        except Exception as e:
            logger.warning(f"Could not auto-register {fname}: {e}")

async def list_datasets(skip: int = 0, limit: int = 10) -> List[DatasetInfo]:
    """Lists datasets from the database."""
    async with get_db_session() as db:
        try:
            dataset_models = await list_datasets_db(db, skip=skip, limit=limit)
            return [
                DatasetInfo(
                    dataset_id=d.id,
                    filename=d.filename,
                    row_count=d.row_count,
                    column_count=d.column_count,
                    columns=d.columns,
                    missing_values=[MissingValueSummary(**mv) for mv in d.missing_values_summary],
                    created_at=d.created_at.isoformat() if d.created_at else None,
                )
                for d in dataset_models
            ]
        except Exception as e:
            logger.error(f"Database error listing datasets: {e}")
            raise HTTPException(
                status_code=HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to retrieve datasets from database: {e}",
            )

async def get_dataset_by_id(dataset_id: str) -> Optional[DatasetInfo]:
    """Retrieves dataset info from the database by ID."""
    async with get_db_session() as db:
        try:
            dataset_model = await get_dataset_by_id_db(db, dataset_id)
            if not dataset_model:
                return None
            return DatasetInfo(
                dataset_id=dataset_model.id,
                filename=dataset_model.filename,
                row_count=dataset_model.row_count,
                column_count=dataset_model.column_count,
                columns=dataset_model.columns,
                missing_values=[MissingValueSummary(**mv) for mv in dataset_model.missing_values_summary],
                created_at=dataset_model.created_at.isoformat() if dataset_model.created_at else None,
            )
        except Exception as e:
            logger.error(f"Database error retrieving dataset {dataset_id}: {e}")
            raise HTTPException(
                status_code=HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to retrieve dataset {dataset_id} from database: {e}",
            )

async def get_dataset_file_path(dataset_id: str) -> Optional[str]:
    """Retrieves the full file path for a given dataset ID."""
    async with get_db_session() as db:
        try:
            file_path = await get_dataset_file_path_db(db, dataset_id)
            if not file_path:
                return None
            if os.path.isabs(file_path) and os.path.exists(file_path):
                return file_path
            # Check relative to root or UPLOAD_FOLDER
            if os.path.exists(file_path):
                return os.path.abspath(file_path)
            candidate = os.path.join(settings.UPLOAD_FOLDER, file_path)
            if os.path.exists(candidate):
                return os.path.abspath(candidate)
            return os.path.abspath(file_path)
        except Exception as e:
            logger.error(f"Database error retrieving file path for dataset {dataset_id}: {e}")
            raise HTTPException(
                status_code=HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to retrieve dataset file path from database: {e}",
            )

async def delete_dataset_by_id(dataset_id: str) -> bool:
    """Deletes a dataset entry and its associated file."""
    async with get_db_session() as db:
        try:
            deleted = await delete_dataset_db(db, dataset_id)
            return deleted
        except Exception as e:
            logger.error(f"Database error deleting dataset {dataset_id}: {e}")
            raise HTTPException(
                status_code=HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to delete dataset {dataset_id} from database: {e}",
            )
