from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Optional

class Settings(BaseSettings):
    APP_NAME: str = "IoT Sentinel AI"
    APP_VERSION: str = "1.0.0"
    API_PREFIX: str = "/api/v1"

    # Database settings
    DATABASE_URL: str = "sqlite+aiosqlite:///./backend/storage/app.db" # Default to local SQLite

    # Storage settings
    UPLOAD_FOLDER: str = "storage/uploads"
    MAX_UPLOAD_SIZE_MB: int = 500 # Aligned with Nginx client_max_body_size 500M and frontend limit

    # CORS settings
    # Use a list of allowed origins for security. Avoid "*" in production.
    CORS_ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://localhost:80",
        "http://localhost",
        "http://frontend:3000",
    ]

    # Dataset source directory (where train.csv, test.csv, validation.csv live)
    DATA_DIR: str = "data"

    # ML settings
    MOCK_INFERENCE_MODE: bool = False # Use real PyTorch MLP + Autoencoder models
    MODEL_ARTIFACTS_DIR: str = "storage/ml_models" # Directory to store trained model artifacts

    # Logging settings
    LOGGING_LEVEL: str = "INFO" # Default logging level

    model_config = SettingsConfigDict(
        env_file=".env", # Load environment variables from .env file
        env_file_encoding="utf-8",
        extra="ignore", # Ignore extra environment variables
    )

settings = Settings()
