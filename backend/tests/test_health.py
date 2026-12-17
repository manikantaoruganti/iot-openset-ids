import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

async def test_health_check_ok(test_client: AsyncClient):
    """
    Test the /health endpoint when the database is available.
    """
    response = await test_client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["app_name"] == "IoT Sentinel AI"
    assert data["version"] == "1.0.0"
    assert data["database_available"] is True

# Add a test for database unavailability if possible (e.g., by temporarily disabling DB connection)
# This might require more complex setup or mocking of the DB session dependency.
# For now, we assume the default setup implies DB availability.

async def test_health_check_db_unavailable(test_client: AsyncClient):
    """
    Test the /health endpoint when the database is unavailable.
    This requires mocking the get_db_health dependency.
    """
    from app.main import app
    from app.db.session import get_db_health

    async def mock_get_db_health():
        return False
    
    app.dependency_overrides[get_db_health] = mock_get_db_health
    try:
        response = await test_client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "error"
        assert data["database_available"] is False
    finally:
        app.dependency_overrides.clear()
