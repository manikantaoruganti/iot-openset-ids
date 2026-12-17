import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

async def test_analytics_overview_empty(test_client: AsyncClient):
    """Tests the analytics overview endpoint when no data exists."""
    response = await test_client.get("/api/v1/analytics/overview")
    assert response.status_code == 200
    data = response.json()
    assert data["total_analyses"] == 0
    assert data["normal_count"] == 0
    assert data["known_attack_count"] == 0
    assert data["potential_unknown_count"] == 0
    assert data["model_usage_counts"] == {}

async def test_analytics_overview_with_data(test_client: AsyncClient, db_session):
    """Tests the analytics overview endpoint with mock data."""
    # Mock data is inserted by db_session fixture
    response = await test_client.get("/api/v1/analytics/overview")
    assert response.status_code == 200
    data = response.json()
    
    # Based on mock data: 3 analyses total
    # Analysis 1: 800 normal, 150 known, 50 unknown
    # Analysis 2: 900 normal, 0 known, 100 unknown
    # Analysis 3: 450 normal, 30 known, 20 unknown
    # Total normal: 800 + 900 + 450 = 2150
    # Total known: 150 + 0 + 30 = 180
    # Total unknown: 50 + 100 + 20 = 170
    assert data["total_analyses"] == 3
    assert data["normal_count"] == 2150
    assert data["known_attack_count"] == 180
    assert data["potential_unknown_count"] == 170
    # Model usage counts are placeholders, check if empty dict is returned
    assert data["model_usage_counts"] == {}

async def test_analytics_attacks_empty(test_client: AsyncClient):
    """Tests the attack distribution endpoint when no data exists."""
    response = await test_client.get("/api/v1/analytics/attacks")
    assert response.status_code == 200
    data = response.json()
    assert data["total_known_attacks"] == 0
    assert data["distributions"] == []

async def test_analytics_attacks_with_data(test_client: AsyncClient, db_session):
    """Tests the attack distribution endpoint with mock data."""
    # Mock data includes:
    # Analysis 1: {"attacks": {"dos": 100, "probe": 50}} -> Total known: 150
    # Analysis 3: {"attacks": {"r2l": 30}} -> Total known: 30
    # Total known attacks = 150 + 30 = 180
    # Counts: dos: 100, probe: 50, r2l: 30
    response = await test_client.get("/api/v1/analytics/attacks")
    assert response.status_code == 200
    data = response.json()
    
    assert data["total_known_attacks"] == 180
    assert len(data["distributions"]) == 3
    
    # Check distributions (order might vary, so check content)
    dist_map = {d["attack_type"]: d for d in data["distributions"]}
    
    assert dist_map["dos"]["count"] == 100
    assert dist_map["dos"]["percentage"] == pytest.approx(100 / 180 * 100, 2)
    
    assert dist_map["probe"]["count"] == 50
    assert dist_map["probe"]["percentage"] == pytest.approx(50 / 180 * 100, 2)
    
    assert dist_map["r2l"]["count"] == 30
    assert dist_map["r2l"]["percentage"] == pytest.approx(30 / 180 * 100, 2)

async def test_analytics_history_empty(test_client: AsyncClient):
    """Tests the analysis history endpoint when no data exists."""
    response = await test_client.get("/api/v1/analytics/history")
    assert response.status_code == 200
    data = response.json()
    assert data["analyses"] == []
    assert data["total"] == 0

async def test_analytics_history_with_data(test_client: AsyncClient, db_session):
    """Tests the analysis history endpoint with mock data."""
    # Mock data includes 3 analyses. Default limit is 10.
    response = await test_client.get("/api/v1/analytics/history")
    assert response.status_code == 200
    data = response.json()
    
    assert data["total"] == 3 # Should reflect the number of items returned (limited by default)
    assert len(data["analyses"]) == 3
    
    # Check details of the first analysis (most recent based on mock data)
    # Mock data timestamps are relative, so check structure and derived category
    first_analysis = data["analyses"][0] # Assuming mock data insertion order or timestamp logic
    
    # Check the most recent analysis (mock_analysis_3)
    assert first_analysis["analysis_id"] == "analysis-003"
    assert first_analysis["dataset_filename"] == "test_network.csv"
    assert first_analysis["model_id"] == "model-v1.0"
    assert first_analysis["prediction_category"] in ["known_attack", "potential_unknown_attack"]
    assert "timestamp" in first_analysis

    # Check the second most recent (mock_analysis_2)
    second_analysis = data["analyses"][1]
    assert second_analysis["analysis_id"] == "analysis-002"
    assert second_analysis["dataset_filename"] == "sample_traffic.csv"
    assert second_analysis["model_id"] == "model-v1.1-anomaly"
    assert second_analysis["prediction_category"] == "potential_unknown_attack" # 100 unknown > 0 known
    
    # Check the oldest (mock_analysis_1)
    third_analysis = data["analyses"][2]
    assert third_analysis["analysis_id"] == "analysis-001"
    assert third_analysis["dataset_filename"] == "sample_traffic.csv"
    assert third_analysis["model_id"] == "model-v1.0"
    assert third_analysis["prediction_category"] == "known_attack" # 150 known > 50 unknown

async def test_analytics_history_pagination(test_client: AsyncClient, db_session):
    """Tests pagination for the analysis history endpoint."""
    # Mock data has 3 analyses. Request history with limit=1.
    response = await test_client.get("/api/v1/analytics/history?limit=1")
    assert response.status_code == 200
    data = response.json()
    
    assert data["total"] == 1 # Should reflect the limit
    assert len(data["analyses"]) == 1
    
    # Request history with limit=2
    response = await test_client.get("/api/v1/analytics/history?limit=2")
    assert response.status_code == 200
    data = response.json()
    
    assert data["total"] == 2 # Should reflect the limit
    assert len(data["analyses"]) == 2
