import logging
from typing import List, Dict, Any

from fastapi import APIRouter, HTTPException
from starlette.status import HTTP_500_INTERNAL_SERVER_ERROR

from app.schemas.common import ErrorResponse
from app.schemas.analytics import AnalyticsOverviewResponse, AttackDistributionResponse, HistoryResponse
from app.services.analytics_service import (
    get_analytics_overview_data,
    get_attack_distribution_data,
    get_analysis_history_data,
)

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get(
    "/overview",
    response_model=AnalyticsOverviewResponse,
    responses={HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse}},
    summary="Get overall analytics overview",
)
async def get_overview_analytics():
    """
    Provides an overview of the system's analytics, including total analyses,
    known attack counts, and unknown rejection counts.
    """
    try:
        data = await get_analytics_overview_data()
        return data
    except Exception as e:
        logger.error(f"Error fetching analytics overview: {e}")
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while fetching analytics overview: {e}",
        )

@router.get(
    "/attacks",
    response_model=AttackDistributionResponse,
    responses={HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse}},
    summary="Get distribution of known attacks",
)
async def get_attack_distribution():
    """
    Returns the distribution of detected known attack types.
    """
    try:
        data = await get_attack_distribution_data()
        return data
    except Exception as e:
        logger.error(f"Error fetching attack distribution: {e}")
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while fetching attack distribution: {e}",
        )

@router.get(
    "/history",
    response_model=HistoryResponse,
    responses={HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse}},
    summary="Get recent analysis history",
)
async def get_analysis_history(limit: int = 10):
    """
    Retrieves a history of recent analyses performed by the system.
    """
    try:
        data = await get_analysis_history_data(limit=limit)
        return data
    except Exception as e:
        logger.error(f"Error fetching analysis history: {e}")
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while fetching analysis history: {e}",
        )
