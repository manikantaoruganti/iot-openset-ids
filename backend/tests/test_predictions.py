import pytest
from typing import List, Dict, Any, Optional
from httpx import AsyncClient
from unittest.mock import patch, MagicMock

pytestmark = pytest.mark.asyncio

# Mock ML components for prediction tests
# We need to mock the ModelLoader and its components to control behavior
# and avoid actual model loading during tests.

# Mock ModelInfo structure
MOCK_MODEL_INFO = {
    "model_id": "mock-model-v1.0",
    "name": "Mock IoT Classifier",
    "version": "1.0",
    "description": "Mock model for development and testing.",
    "task": "classification",
    "availability": "available",
    "metadata": {"mock_mode": True},
    "trained_at": "2023-01-01T00:00:00Z",
    "created_at": "2023-01-01T00:00:00Z",
}

# Mock PredictionResult structure
MOCK_PREDICTION_RESULT_NORMAL = {
    "label": "normal", "category": "normal", "confidence_score": 0.95, "rejection_reason": None, "model_version": "1.0"
}
MOCK_PREDICTION_RESULT_KNOWN_ATTACK = {
    "label": "dos_attack", "category": "known_attack", "confidence_score": 0.88, "rejection_reason": None, "model_version": "1.0"
}
MOCK_PREDICTION_RESULT_POTENTIAL_UNKNOWN = {
    "label": "potential_unknown", "category": "potential_unknown_attack", "confidence_score": 0.65, "rejection_reason": "Confidence score (0.6500) below threshold (0.7).", "model_version": "1.0"
}

# Mock Predictor class
class MockPredictorForTest:
    def __init__(self):
        self.model = "mock_model_instance"
        self.mock_data_counter = 0

    async def predict(self, data: any) -> List[Dict[str, Any]]:
        num_samples = len(data)
        results = []
        for i in range(num_samples):
            sample_index = self.mock_data_counter + i
            if sample_index % 3 == 0:
                results.append(MOCK_PREDICTION_RESULT_NORMAL)
            elif sample_index % 3 == 1:
                results.append(MOCK_PREDICTION_RESULT_KNOWN_ATTACK)
            else:
                results.append(MOCK_PREDICTION_RESULT_POTENTIAL_UNKNOWN)
        self.mock_data_counter += num_samples
        return results

# Mock Preprocessor class
class MockPreprocessorForTest:
    def __init__(self):
        self.fitted = True
    def is_fitted(self): return self.fitted
    def transform(self, data): return data # No-op transform

# Mock UnknownRejectionHandler class
class MockUnknownRejectionHandlerForTest:
    def __init__(self, confidence_threshold=0.7):
        self.confidence_threshold = confidence_threshold
    def apply_rejection(self, prediction):
        # Simulate rejection logic based on mock results
        if prediction["confidence_score"] < self.confidence_threshold and prediction["category"] != "normal":
            prediction["category"] = "potential_unknown_attack"
            prediction["label"] = "potential_unknown"
            prediction["rejection_reason"] = f"Confidence score ({prediction['confidence_score']:.4f}) below threshold ({self.confidence_threshold})."
        return prediction

# Mock ModelLoader class
class MockModelLoaderForTest:
    def __init__(self, artifacts_dir):
        self.artifacts_dir = artifacts_dir
        self.loaded_model_artifacts = None

    async def discover_models(self): return [] # No models discovered in mock loader

    async def load_primary_model(self):
        # Return mock components
        mock_predictor = MockPredictorForTest()
        mock_preprocessor = MockPreprocessorForTest()
        mock_rejection_handler = MockUnknownRejectionHandlerForTest(confidence_threshold=0.7)
        
        self.loaded_model_artifacts = {
            "predictor": mock_predictor,
            "preprocessor": mock_preprocessor,
            "unknown_rejection_handler": mock_rejection_handler,
            "model_info": MOCK_MODEL_INFO
        }
        return self.loaded_model_artifacts

# --- Tests ---

async def test_analyze_dataset_success_mock_mode(test_client: AsyncClient, db_session):
    """Tests dataset analysis endpoint in mock mode."""
    # Upload a dataset first to get a dataset_id
    file_content = "col1,col2,col3\n1,a,1.1\n2,b,2.2\n3,c,3.3"
    files = {"file": ("dummy_data.csv", file_content.encode(), "text/csv")}
    upload_response = await test_client.post("/api/v1/datasets/upload", files=files)
    assert upload_response.status_code == 200
    dataset_id = upload_response.json()["dataset_id"]

    # Make the prediction request
    prediction_request = {"dataset_id": dataset_id}
    response = await test_client.post("/api/v1/predictions/analyze", json=prediction_request)

    assert response.status_code == 200
    data = response.json()
    assert "analysis_id" in data
    assert "Analysis" in data["message"] and "successfully" in data["message"]

    # Retrieve the analysis results
    analysis_id = data["analysis_id"]
    result_response = await test_client.get(f"/api/v1/predictions/{analysis_id}")
    assert result_response.status_code == 200
    result_data = result_response.json()
    
    assert result_data["analysis_id"] == analysis_id
    assert result_data["dataset_summary"]["dataset_id"] == dataset_id
    assert result_data["model_info"]["name"] == MOCK_MODEL_INFO["name"]
    assert result_data["model_info"]["version"] == MOCK_MODEL_INFO["version"]
    assert result_data["prediction_summary"]["total_samples"] == 3
    # Check counts based on mock predictor logic (3 samples: normal, known, unknown)
    assert result_data["prediction_summary"]["normal_count"] == 1
    assert result_data["prediction_summary"]["known_attack_count"] == 1
    assert result_data["prediction_summary"]["potential_unknown_count"] == 1
    assert result_data["prediction_summary"]["unavailable_count"] == 0

async def test_analyze_dataset_model_unavailable(test_client: AsyncClient, db_session):
    """Tests analysis when the ML model is unavailable."""
    # Upload a dataset
    file_content = "col1,col2\n1,a\n2,b"
    files = {"file": ("data.csv", file_content.encode(), "text/csv")}
    upload_response = await test_client.post("/api/v1/datasets/upload", files=files)
    dataset_id = upload_response.json()["dataset_id"]

    # Mock the prediction service to simulate model unavailability
    # This involves patching the analyze_dataset_for_predictions function or its dependencies
    
    # Option 1: Patch the service function directly
    async def mock_analyze_unavailable(dataset_id, dataset_path, max_rows=None):
        # Simulate the behavior when predictor is None
        analysis_id = "mock-unavailable-analysis-id"
        prediction_summary = {
            "total_samples": 0,
            "normal_count": 0, "known_attack_count": 0, "potential_unknown_count": 0,
            "unavailable_count": 1,
            "error": "ML model not available.",
            "timestamp": "2023-01-01T12:00:00Z" # Mock timestamp
        }
        # Save the record to DB (need access to db_session)
        from app.db.session import get_db_session
        from app.db.repository import save_analysis_record
        async with get_db_session() as db:
            await save_analysis_record(db, analysis_id, dataset_id, "unknown_model", prediction_summary)
        return analysis_id

    with patch("app.api.routes.predictions.analyze_dataset_for_predictions", new=mock_analyze_unavailable):
        response = await test_client.post("/api/v1/predictions/analyze", json={"dataset_id": dataset_id})

    assert response.status_code == 200
    data = response.json()
    assert data["analysis_id"] == "mock-unavailable-analysis-id"

    # Check the retrieved results
    result_response = await test_client.get(f"/api/v1/predictions/{data['analysis_id']}")
    assert result_response.status_code == 200
    result_data = result_response.json()
    assert result_data["prediction_summary"]["unavailable_count"] == 1
    assert result_data["prediction_summary"]["error"] == "ML model not available."

async def test_analyze_dataset_dataset_not_found(test_client: AsyncClient):
    """Tests analysis request with a non-existent dataset ID."""
    prediction_request = {"dataset_id": "non-existent-dataset-id"}
    response = await test_client.post("/api/v1/predictions/analyze", json=prediction_request)
    
    assert response.status_code == 400
    data = response.json()
    assert data["detail"] == "Dataset with ID 'non-existent-dataset-id' not found."

async def test_get_prediction_analysis_found(test_client: AsyncClient, db_session):
    """Tests retrieving prediction analysis results by ID."""
    # First, perform an analysis to get an analysis_id
    file_content = "col1,col2\n1,a\n2,b\n3,c"
    files = {"file": ("data.csv", file_content.encode(), "text/csv")}
    upload_response = await test_client.post("/api/v1/datasets/upload", files=files)
    dataset_id = upload_response.json()["dataset_id"]
    
    # Mock the prediction service to ensure a specific analysis_id is returned and saved
    mock_analysis_id = "test-analysis-id-123"
    async def mock_analyze_and_save(dataset_id, dataset_path, max_rows=None):
        # Simulate saving a record
        from app.db.session import get_db_session
        from app.db.repository import save_analysis_record
        summary = {"total_samples": 3, "normal_count": 1, "known_attack_count": 1, "potential_unknown_count": 1, "unavailable_count": 0}
        async with get_db_session() as db:
            await save_analysis_record(db, mock_analysis_id, dataset_id, "mock-model-v1.0", summary)
        return mock_analysis_id

    with patch("app.api.routes.predictions.analyze_dataset_for_predictions", new=mock_analyze_and_save):
        response = await test_client.post("/api/v1/predictions/analyze", json={"dataset_id": dataset_id})
        assert response.status_code == 200
        analysis_id = response.json()["analysis_id"]
        assert analysis_id == mock_analysis_id

    # Now, retrieve the results using the obtained analysis_id
    result_response = await test_client.get(f"/api/v1/predictions/{analysis_id}")
    assert result_response.status_code == 200
    result_data = result_response.json()
    
    assert result_data["analysis_id"] == analysis_id
    assert "prediction_summary" in result_data
    assert result_data["prediction_summary"]["total_samples"] == 3

async def test_get_prediction_analysis_not_found(test_client: AsyncClient):
    """Tests retrieving prediction analysis results for a non-existent ID."""
    non_existent_id = "non-existent-analysis-id"
    response = await test_client.get(f"/api/v1/predictions/{non_existent_id}")
    
    assert response.status_code == 400
    data = response.json()
    assert data["detail"] == f"Analysis with ID '{non_existent_id}' not found."

# --- Test ML Component Initialization ---
# This test ensures that ML components are loaded correctly (or mock mode is active)
# It indirectly tests the initialization logic in prediction_service.py

async def test_ml_components_initialization(test_client: AsyncClient):
    """Tests that ML components are initialized (either mock or real)."""
    # This test primarily checks if the application starts without errors related to ML loading.
    # We can indirectly check by making a prediction request.
    
    # Ensure mock mode is enabled by default in test environment setup
    # If we wanted to test real loading, we'd need to mock the artifacts directory and files.
    
    # Upload a dataset
    file_content = "col1\n1\n2\n3"
    files = {"file": ("data.csv", file_content.encode(), "text/csv")}
    upload_response = await test_client.post("/api/v1/datasets/upload", files=files)
    dataset_id = upload_response.json()["dataset_id"]

    # Make a prediction request
    response = await test_client.post("/api/v1/predictions/analyze", json={"dataset_id": dataset_id})
    assert response.status_code == 200
    
    # Check the summary to ensure it reflects mock predictions
    analysis_id = response.json()["analysis_id"]
    result_response = await test_client.get(f"/api/v1/predictions/{analysis_id}")
    assert result_response.status_code == 200
    result_data = result_response.json()
    
    # Check if mock mode produced expected results (1 normal, 1 known, 1 unknown for 3 samples)
    assert result_data["prediction_summary"]["total_samples"] == 3
    assert result_data["prediction_summary"]["normal_count"] == 1
    assert result_data["prediction_summary"]["known_attack_count"] == 1
    assert result_data["prediction_summary"]["potential_unknown_count"] == 1
