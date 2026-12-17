from fastapi import APIRouter

from app.api.routes import (
    health,
    datasets,
    predictions,
    analytics,
    models,
    reports,
)

api_router = APIRouter()

# Register routers from different modules
api_router.include_router(health.router, prefix="/health", tags=["Health"])

api_router.include_router(datasets.router, prefix="/datasets", tags=["Datasets"])
api_router.include_router(predictions.router, prefix="/predictions", tags=["Predictions"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
api_router.include_router(models.router, prefix="/models", tags=["Models"])
api_router.include_router(reports.router, prefix="/reports", tags=["Reports"])
