import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import RedirectResponse

from app.core.config import settings
from app.core.logging import setup_logging
from app.core.exceptions import CustomException, custom_exception_handler
from app.api.router import api_router
from app.db.session import close_db_connection, connect_to_db

from app.api.routes.health import get_health_status

# Setup logging
setup_logging(settings.LOGGING_LEVEL)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan management.
    Initializes database connection and sets up logging.
    Cleans up database connection on shutdown.
    """
    logger.info("Application starting up...")
    await connect_to_db()
    logger.info("Database connected.")
    
    from app.services.prediction_service import initialize_ml_components
    await initialize_ml_components()

    from app.services.dataset_service import auto_register_datasets
    await auto_register_datasets()

    logger.info(f"Mock inference mode: {settings.MOCK_INFERENCE_MODE}")
    if not settings.MOCK_INFERENCE_MODE:
        logger.info("Real ML inference is enabled with PyTorch MLP & Autoencoder.")
    yield
    logger.info("Application shutting down...")
    await close_db_connection()
    logger.info("Database connection closed.")

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add exception handlers
app.add_exception_handler(CustomException, custom_exception_handler)

# Include the main API router
app.include_router(api_router, prefix=settings.API_PREFIX)

# Add a root redirect to the API docs
@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs")

# Health check endpoint directly in main
@app.get("/health", tags=["Health"])
async def health_check(health_data: dict = Depends(get_health_status)):
    """
    Lightweight health check endpoint.
    Checks basic application status and database connectivity.
    """
    return health_data

if __name__ == "__main__":
    logger.info("Starting Uvicorn server...")
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level=settings.LOGGING_LEVEL.lower(),
    )
