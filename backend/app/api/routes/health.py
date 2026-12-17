from fastapi import APIRouter, Depends
from app.core.config import settings
from app.db.session import get_db_health
from app.services.prediction_service import get_runtime_model_state

router = APIRouter()

@router.get("/")
@router.get("")
async def get_health_status(db_available: bool = Depends(get_db_health)):
    """
    Provides the health status of the application, database, and ML model loading state.
    """
    ml_state = get_runtime_model_state()
    return {
        "status": "ok" if db_available else "error",
        "app_name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database_available": db_available,
        "mock_inference_mode": ml_state["mock_inference_mode"],
        "ml_model_loaded": ml_state["predictor_loaded"],
        "ml_model_status": ml_state["loading_status"],
        "ml_model_error": ml_state["loading_error"],
    }
