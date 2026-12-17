import logging

from fastapi import APIRouter, HTTPException
from starlette.status import HTTP_400_BAD_REQUEST, HTTP_500_INTERNAL_SERVER_ERROR

from app.schemas.common import ErrorResponse
from app.schemas.report import ReportResponse
from app.services.report_service import get_report_for_analysis

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get(
    "/{analysis_id}",
    response_model=ReportResponse,
    responses={
        HTTP_400_BAD_REQUEST: {"model": ErrorResponse},
        HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse},
    },
    summary="Get detailed report for an analysis",
)
async def get_analysis_report(analysis_id: str):
    """
    Retrieves a comprehensive report for a specific analysis ID.
    """
    try:
        report = await get_report_for_analysis(analysis_id)
        if report is None:
            raise HTTPException(
                status_code=HTTP_400_BAD_REQUEST,
                detail=f"Report for analysis ID '{analysis_id}' not found.",
            )
        return report
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error fetching report for analysis ID '{analysis_id}': {e}")
        raise HTTPException(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while fetching the report: {e}",
        )
