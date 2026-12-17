import logging
import os
import shutil
from typing import List, Optional

from fastapi import APIRouter, File, UploadFile, HTTPException, Form, Body
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.status import HTTP_400_BAD_REQUEST, HTTP_413_REQUEST_ENTITY_TOO_LARGE, HTTP_500_INTERNAL_SERVER_ERROR

from app.core.config import settings
from app.schemas.common import PaginatedResponse, ErrorResponse
from app.schemas.dataset import (
    DatasetUploadResponse,
    DatasetRegisterRequest,
    DatasetValidationRequest,
    DatasetValidationResponse,
    DatasetInfo,
    MissingValueSummary,
)
from app.services.dataset_service import (
    save_uploaded_file,
    validate_csv_file,
    get_dataset_metadata,
    create_dataset_entry,
    register_local_dataset,
    list_datasets,
    get_dataset_by_id,
    delete_dataset_by_id,
)


logger = logging.getLogger(__name__)

router = APIRouter()

# Constants
MAX_FILE_SIZE_BYTES = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

@router.post(
    "/upload",
    response_model=DatasetUploadResponse,
    responses={
        HTTP_400_BAD_REQUEST: {"model": ErrorResponse},
        HTTP_413_REQUEST_ENTITY_TOO_LARGE: {"model": ErrorResponse},
        HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse},
    },
    summary="Upload and validate a CSV dataset",
)
async def upload_dataset(
    file: UploadFile = File(..., description="The CSV file to upload."),
):
    """
    Accepts a CSV file upload, validates its format and size,
    and returns metadata about the dataset.
    """
    if not file.filename:
        raise HTTPException(
            status_code=HTTP_400_BAD_REQUEST,
            detail="No filename provided.",
        )

    # Basic filename sanitization to prevent path traversal
    safe_filename = os.path.basename(file.filename)
    if safe_filename != file.filename:
        logger.warning(f"Filename manipulation detected: original='{file.filename}', safe='{safe_filename}'")
        # Optionally, reject or use a completely generated name
        # For now, we proceed with the safe name but log the event.

    # Check file size
    # Read the file in chunks to avoid loading the whole file into memory if it's huge
    file_size = 0
    temp_file_path = os.path.join(settings.UPLOAD_FOLDER, safe_filename) # Temporary path for initial check

    try:
        # Ensure upload directory exists
        os.makedirs(settings.UPLOAD_FOLDER, exist_ok=True)

        with open(temp_file_path, "wb") as buffer:
            while True:
                chunk = await file.read(1024 * 1024) # Read in 1MB chunks
                if not chunk:
                    break
                buffer.write(chunk)
                file_size += len(chunk)
                if file_size > MAX_FILE_SIZE_BYTES:
                    logger.error(f"File '{safe_filename}' exceeds maximum upload size of {settings.MAX_UPLOAD_SIZE_MB}MB.")
                    os.remove(temp_file_path) # Clean up partially uploaded file
                    raise HTTPException(
                        status_code=HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File exceeds maximum upload size of {settings.MAX_UPLOAD_SIZE_MB}MB.",
                    )
    except Exception as e:
        logger.error(f"Error during file upload for '{safe_filename}': {e}")
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during file upload: {e}",
        )
    finally:
        await file.close() # Ensure the file handle is closed

    # Now, validate the content of the uploaded file
    try:
        validation_result = await validate_csv_file(temp_file_path)
        if not validation_result.is_valid:
            logger.warning(f"Dataset validation failed for '{safe_filename}': {validation_result.error_message}")
            os.remove(temp_file_path) # Clean up invalid file
            raise HTTPException(
                status_code=HTTP_400_BAD_REQUEST,
                detail=f"Dataset validation failed: {validation_result.error_message}",
            )

        # If validation passes, save the file permanently and get metadata
        final_dataset_info = await get_dataset_metadata(temp_file_path)
        saved_dataset_id, storage_filename = await save_uploaded_file(temp_file_path, safe_filename)
        await create_dataset_entry(
            dataset_id=saved_dataset_id,
            filename=safe_filename,
            storage_path=storage_filename,
            metadata=final_dataset_info
        )

        logger.info(f"Successfully uploaded and validated dataset '{safe_filename}' (ID: {saved_dataset_id}). Rows: {final_dataset_info.get('row_count')}, Columns: {final_dataset_info.get('column_count')}")

        return DatasetUploadResponse(
            dataset_id=saved_dataset_id,
            filename=safe_filename,
            row_count=final_dataset_info.get("row_count", 0),
            column_count=final_dataset_info.get("column_count", 0),
            columns=final_dataset_info.get("columns", []),
            missing_values=final_dataset_info.get("missing_values", []),
            validation_status=validation_result,
            message="Dataset uploaded and validated successfully.",
        )

    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error processing validated dataset '{safe_filename}': {e}")
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during dataset processing: {e}",
        )

@router.post(
    "/register-local",
    response_model=DatasetInfo,
    responses={
        HTTP_400_BAD_REQUEST: {"model": ErrorResponse},
        HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse},
    },
    summary="Register an existing local dataset without uploading",
)
async def register_local(request: DatasetRegisterRequest):
    """
    Safely registers an existing dataset file from the local storage or data directory.
    """
    try:
        return await register_local_dataset(request.filename, request.split_name)
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error registering local dataset '{request.filename}': {e}")
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while registering dataset: {e}",
        )

@router.get(
    "/",
    response_model=PaginatedResponse[DatasetInfo],
    responses={HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse}},
    summary="List all uploaded datasets",
)
async def list_all_datasets(
    skip: int = 0,
    limit: int = 10,
):
    """
    Retrieves a paginated list of all uploaded datasets.
    """
    try:
        datasets_data = await list_datasets(skip=skip, limit=limit)
        return PaginatedResponse(
            items=datasets_data,
            total=len(datasets_data), # Note: In a real DB, this would be a count query
            skip=skip,
            limit=limit,
        )
    except Exception as e:
        logger.error(f"Error listing datasets: {e}")
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while retrieving datasets: {e}",
        )

@router.get(
    "/{dataset_id}",
    response_model=DatasetInfo,
    responses={
        HTTP_400_BAD_REQUEST: {"model": ErrorResponse},
        HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse},
    },
    summary="Get dataset information by ID",
)
async def get_dataset_details(dataset_id: str):
    """
    Retrieves detailed information about a specific dataset using its ID.
    """
    try:
        dataset_info = await get_dataset_by_id(dataset_id)
        if not dataset_info:
            raise HTTPException(
                status_code=HTTP_400_BAD_REQUEST,
                detail=f"Dataset with ID '{dataset_id}' not found.",
            )
        return dataset_info
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error retrieving dataset '{dataset_id}': {e}")
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while retrieving dataset '{dataset_id}': {e}",
        )

@router.delete(
    "/{dataset_id}",
    status_code=204,
    responses={
        HTTP_400_BAD_REQUEST: {"model": ErrorResponse},
        HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse},
    },
    summary="Delete a dataset by ID",
)
async def delete_dataset(dataset_id: str):
    """
    Deletes a dataset and its associated files and database records.
    """
    try:
        deleted = await delete_dataset_by_id(dataset_id)
        if not deleted:
            raise HTTPException(
                status_code=HTTP_400_BAD_REQUEST,
                detail=f"Dataset with ID '{dataset_id}' not found or could not be deleted.",
            )
        logger.info(f"Dataset with ID '{dataset_id}' deleted successfully.")
        return JSONResponse(status_code=204, content=None)
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error deleting dataset '{dataset_id}': {e}")
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while deleting dataset '{dataset_id}': {e}",
        )

# Placeholder for future validation endpoint if needed separately
# @router.post(
#     "/validate",
#     response_model=DatasetValidationResponse,
#     responses={HTTP_400_BAD_REQUEST: {"model": ErrorResponse}},
#     summary="Validate an existing dataset",
# )
# async def validate_existing_dataset(request: DatasetValidationRequest):
#     """
#     Validates an existing dataset identified by its ID.
#     """
#     # This would involve fetching the file path from the DB using dataset_id
#     # and then calling validate_csv_file.
#     # For now, validation is part of the upload process.
#     raise NotImplementedError("Dataset validation for existing datasets is not yet implemented.")
