import logging
from typing import List, Dict, Any

from fastapi import APIRouter, HTTPException
from starlette.status import HTTP_500_INTERNAL_SERVER_ERROR, HTTP_404_NOT_FOUND

from app.schemas.common import ErrorResponse
from app.schemas.model import ModelInfo
from app.services.model_service import (
    get_available_models,
    get_model_by_id,
)

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get(
    "/",
    response_model=List[ModelInfo],
    responses={HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse}},
    summary="List all available models",
)
async def list_models():
    """
    Retrieves a list of all available ML models, including their metadata.
    """
    try:
        models = await get_available_models()
        return models
    except Exception as e:
        logger.error(f"Error listing models: {e}")
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while retrieving models: {e}",
        )

@router.get(
    "/{model_id}",
    response_model=ModelInfo,
    responses={
        HTTP_404_NOT_FOUND: {"model": ErrorResponse},
        HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse},
    },
    summary="Get model information by ID",
)
async def get_model_details(model_id: str):
    """
    Retrieves detailed information about a specific model using its ID.
    """
    try:
        model_info = await get_model_by_id(model_id)
        if not model_info:
            raise HTTPException(
                status_code=HTTP_404_NOT_FOUND,
                detail=f"Model with ID '{model_id}' not found.",
            )
        return model_info
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error retrieving model '{model_id}': {e}")
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while retrieving model '{model_id}': {e}",
        )
