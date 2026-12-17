import pytest
from unittest.mock import patch
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

async def test_get_report_found(test_client: AsyncClient, db_session):
    """Tests retrieving a report for an existing analysis."""
    # First, perform an analysis to create records
    file_content = "col1,col2,col3\n1,a,1.1\n2,b,2.2\n3,c,3.3\n4,d,4.4"
    files = {"file": ("report_data.csv", file_content.encode(), "text/csv")}
    upload_response = await test_client.post("/api/v1/datasets/upload", files=files)
    dataset_id = upload_response.json()["dataset_id"]

    # Mock the prediction service to ensure specific results are saved
    mock_analysis_id = "report-test-analysis-id"
    mock_summary = {
        "total_samples": 4,
        "normal_count": 2,
        "known_attack_count": 1,
        "potential_unknown_count": 1,
        "unavailable_count": 0,
        "attacks": {"dos": 1} # Example detailed attack info
    }
    async def mock_analyze_and_save(dataset_id, dataset_path, max_rows=None):
        from app.db.session import get_db_session
        from app.db.repository import save_analysis_record
        async with get_db_session() as db:
            await save_analysis_record(db, mock_analysis_id, dataset_id, "model-v1.0", mock_summary)
        return mock_analysis_id

    with patch("app.api.routes.predictions.analyze_dataset_for_predictions", new=mock_analyze_and_save):
        response = await test_client.post("/api/v1/predictions/analyze", json={"dataset_id": dataset_id})
        assert response.status_code == 200
        assert response.json()["analysis_id"] == mock_analysis_id

    # Now, retrieve the report
    response = await test_client.get(f"/api/v1/reports/{mock_analysis_id}")
    assert response.status_code == 200
    data = response.json()

    assert data["analysis_id"] == mock_analysis_id
    assert "dataset_summary" in data
    assert "model_metadata" in data
    assert "prediction_summary" in data
    assert "evaluation_metrics" in data
    assert "timestamp" in data

    # Verify dataset summary details
    assert data["dataset_summary"]["dataset_id"] == dataset_id
    assert data["dataset_summary"]["filename"] == "report_data.csv"
    assert data["dataset_summary"]["row_count"] == 4

    # Verify model metadata details (using mock model info)
    assert data["model_metadata"]["name"] == "IoTClassifier" # From mock data repo
    assert data["model_metadata"]["version"] == "1.0"
    assert data["model_metadata"]["task"] == "classification"

    # Verify prediction summary
    assert data["prediction_summary"]["total_samples"] == 4
    assert data["prediction_summary"]["normal_count"] == 2
    assert data["prediction_summary"]["known_attack_count"] == 1
    assert data["prediction_summary"]["potential_unknown_count"] == 1

    # Verify unlabeled inference statistics (separated from labeled evaluation metrics)
    assert data["inference_statistics"]["total_flows_analyzed"] == 4
    assert data["inference_statistics"]["normal_flows"] == 2
    assert data["inference_statistics"]["known_attack_flows"] == 1
    assert data["inference_statistics"]["rejected_unknown_flows"] == 1
    assert data["inference_statistics"]["unknown_rejection_rate_percent"] == pytest.approx(25.0)

    # Verify evaluation_metrics does not fabricate accuracy_overall on unlabeled inference
    assert "accuracy_overall" not in data["evaluation_metrics"]
    assert data["evaluation_metrics"]["evaluation_status"] == "unlabeled_inference_only"

async def test_get_report_not_found(test_client: AsyncClient):
    """Tests retrieving a report for a non-existent analysis ID."""
    non_existent_id = "non-existent-report-id"
    response = await test_client.get(f"/api/v1/reports/{non_existent_id}")
    
    assert response.status_code == 400
    data = response.json()
    assert data["detail"] == f"Report for analysis ID '{non_existent_id}' not found."

# Add tests for edge cases:
# - Analysis record exists but dataset or model is missing (data integrity issue)
# - Prediction summary is empty or malformed

async def test_get_report_data_integrity_issue(test_client: AsyncClient, db_session):
    """Tests report retrieval when associated dataset or model is missing."""
    # Manually create an analysis record pointing to non-existent dataset/model
    from app.db.session import get_db_session
    from app.db.repository import save_analysis_record
    
    malformed_analysis_id = "malformed-analysis-id"
    async with get_db_session() as db:
        await save_analysis_record(
            db,
            malformed_analysis_id,
            dataset_id="missing-dataset-id",
            model_id="missing-model-id",
            prediction_summary={"total_samples": 10, "normal_count": 5, "known_attack_count": 3, "potential_unknown_count": 2}
        )
    
    response = await test_client.get(f"/api/v1/reports/{malformed_analysis_id}")
    
    # Expecting a 400 or 500 error due to data integrity issue
    assert response.status_code == 400 # Or 500 depending on how service handles it
    data = response.json()
    assert "not found" in data["detail"] or "Data integrity issue" in data["detail"]
