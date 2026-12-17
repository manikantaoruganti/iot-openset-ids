import logging
from typing import Dict, Any, Optional

from fastapi import APIRouter, HTTPException, Body, Query
from starlette.status import HTTP_400_BAD_REQUEST, HTTP_500_INTERNAL_SERVER_ERROR

from app.schemas.common import ErrorResponse
from app.schemas.prediction import (
    PredictionRequest,
    PredictionResponse,
    FlowPredictionListResponse,
)
from app.services.prediction_service import (
    analyze_dataset_for_predictions,
    get_analysis_result_by_id,
    get_analysis_flows,
)
from app.services.dataset_service import get_dataset_file_path

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post(
    "/analyze",
    response_model=PredictionResponse,
    responses={
        HTTP_400_BAD_REQUEST: {"model": ErrorResponse},
        HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse},
    },
    summary="Analyze a dataset for predictions",
)
async def analyze_dataset(
    request: PredictionRequest = Body(...),
):
    """
    Accepts a dataset identifier, performs inference using the PyTorch model,
    and returns an analysis ID.
    """
    dataset_id = request.dataset_id

    try:
        dataset_path = await get_dataset_file_path(dataset_id)
        if not dataset_path:
            raise HTTPException(
                status_code=HTTP_400_BAD_REQUEST,
                detail=f"Dataset with ID '{dataset_id}' not found.",
            )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error checking dataset existence for ID '{dataset_id}': {e}")
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while verifying dataset: {e}",
        )

    try:
        analysis_id = await analyze_dataset_for_predictions(
            dataset_id=dataset_id,
            dataset_path=dataset_path,
            max_rows=request.max_rows
        )
        logger.info(f"Analysis initiated for dataset ID '{dataset_id}'. Analysis ID: {analysis_id}")
        return PredictionResponse(
            analysis_id=analysis_id,
            message="Analysis completed successfully. Use GET /predictions/{analysis_id} to retrieve results.",
        )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error during prediction analysis for dataset ID '{dataset_id}': {e}", exc_info=True)
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during prediction analysis: {e}",
        )

@router.get(
    "/{analysis_id}",
    response_model=Dict[str, Any],
    responses={
        HTTP_400_BAD_REQUEST: {"model": ErrorResponse},
        HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse},
    },
    summary="Retrieve prediction analysis results",
)
async def get_prediction_analysis(analysis_id: str):
    """
    Retrieves the results of a previous prediction analysis by its ID.
    """
    try:
        analysis_results = await get_analysis_result_by_id(analysis_id)
        if analysis_results is None:
            raise HTTPException(
                status_code=HTTP_400_BAD_REQUEST,
                detail=f"Analysis with ID '{analysis_id}' not found.",
            )
        return analysis_results
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error retrieving analysis results for ID '{analysis_id}': {e}")
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while retrieving analysis results: {e}",
        )

@router.get(
    "/{analysis_id}/flows",
    response_model=FlowPredictionListResponse,
    responses={
        HTTP_400_BAD_REQUEST: {"model": ErrorResponse},
        HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse},
    },
    summary="Retrieve paginated flow records for an analysis",
)
async def get_prediction_flows(
    analysis_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    category: Optional[str] = Query(None, description="Optional category filter (normal, known_attack, potential_unknown_attack)"),
):
    """
    Retrieves flow records with pagination and category filtering.
    """
    try:
        return await get_analysis_flows(
            analysis_id=analysis_id,
            skip=skip,
            limit=limit,
            category=category
        )
    except Exception as e:
        logger.error(f"Error retrieving flows for analysis ID '{analysis_id}': {e}")
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while retrieving flow records: {e}",
        )
