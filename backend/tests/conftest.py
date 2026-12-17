import pytest
import pytest_asyncio
import os
import shutil
import asyncio
from typing import Generator, AsyncGenerator

from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.main import app
from app.core.config import settings
from app.db.session import AsyncSessionLocal, engine as db_engine # Import the engine from app.db.session
from app.db.repository import insert_mock_data # Import mock data insertion function

# --- Configuration for Tests ---
TEST_DATABASE_URL = "sqlite+aiosqlite:///backend/tests/test_temp.db"
TEST_UPLOAD_FOLDER = "backend/tests/temp_uploads"
TEST_MODEL_ARTIFACTS_DIR = "backend/tests/temp_ml_models"

# --- Fixtures ---

@pytest.fixture(scope="session")
def event_loop():
    """Provides an asyncio event loop for tests."""
    return asyncio.new_event_loop()

@pytest_asyncio.fixture(scope="session")
async def async_db_engine():
    """Creates a temporary async database engine for tests."""
    test_db_file = os.path.join("backend", "tests", "test_temp.db")
    if os.path.exists(test_db_file):
        try:
            os.remove(test_db_file)
        except Exception:
            pass

    test_engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool, connect_args={"check_same_thread": False})

    import app.db.session as session_module
    orig_engine = session_module.engine
    orig_session_local = session_module.AsyncSessionLocal
    session_module.engine = test_engine
    session_module.AsyncSessionLocal = sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    yield test_engine

    await test_engine.dispose()
    session_module.engine = orig_engine
    session_module.AsyncSessionLocal = orig_session_local
    if os.path.exists(test_db_file):
        try:
            os.remove(test_db_file)
        except Exception:
            pass

@pytest_asyncio.fixture(scope="session")
async def create_test_tables(async_db_engine):
    """Creates database tables for tests."""
    from app.db.base import Base
    from app.db.models import Dataset, Model, Analysis, FlowPrediction
    
    async with async_db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with async_db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest_asyncio.fixture(scope="function", autouse=True)
async def clean_db_per_test(async_db_engine, create_test_tables):
    """Ensures a clean database state for each test function."""
    yield
    from app.db.base import Base
    async with async_db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

@pytest_asyncio.fixture(scope="function")
async def db_session(async_db_engine) -> AsyncGenerator[AsyncSession, None]:
    """Provides a database session with mock data inserted."""
    TestAsyncSessionLocal = sessionmaker(
        bind=async_db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    
    session = TestAsyncSessionLocal()
    try:
        await insert_mock_data(session)
        yield session
    finally:
        await session.close()

@pytest_asyncio.fixture(scope="function")
async def test_client():
    """Provides an AsyncClient for making requests to the test application."""
    settings.CORS_ALLOWED_ORIGINS = ["http://localhost:5173"]
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """Sets up and tears down test-specific directories."""
    # Create temporary directories
    os.makedirs(TEST_UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(TEST_MODEL_ARTIFACTS_DIR, exist_ok=True)
    
    # Override settings to point to test directories
    settings.UPLOAD_FOLDER = TEST_UPLOAD_FOLDER
    settings.MODEL_ARTIFACTS_DIR = TEST_MODEL_ARTIFACTS_DIR
    settings.MOCK_INFERENCE_MODE = True # Ensure mock mode is enabled for tests

    yield

    # Clean up temporary directories
    if os.path.exists(TEST_UPLOAD_FOLDER):
        shutil.rmtree(TEST_UPLOAD_FOLDER)
    if os.path.exists(TEST_MODEL_ARTIFACTS_DIR):
        shutil.rmtree(TEST_MODEL_ARTIFACTS_DIR)

# --- Helper Functions ---

def get_test_file_path(filename: str) -> str:
    """Returns the absolute path to a test file."""
    return os.path.join("tests", "test_data", filename)

# --- Mocking ML components if needed ---
# You might need to patch ML components if they have external dependencies
# or complex loading logic that you want to control during tests.
# Example using unittest.mock:
# from unittest.mock import patch
#
# @pytest.fixture
# def mock_ml_components():
#     with patch("app.services.prediction_service.ModelLoader") as MockModelLoader:
#         # Configure MockModelLoader behavior here
#         yield MockModelLoader
