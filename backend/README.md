# IoT Sentinel AI Backend

This is the backend service for the IoT Sentinel AI project, focusing on Deep Learning-Based IoT Intrusion Detection with Unseen-Attack Rejection.

## 1. Purpose and Architecture

The backend provides a RESTful API for managing datasets, performing intrusion detection predictions, retrieving model information, and accessing analytics and reports. It follows a layered architecture:

-   **API Routes:** Handles incoming HTTP requests, validates input, and orchestrates responses.
-   **Services:** Contains business logic, interacting with repositories and ML components.
-   **Repositories:** Manages data persistence (database interactions).
-   **ML Components:** Integrates with machine learning models for inference and preprocessing.
-   **Core:** Handles configuration, logging, and exception management.

## 2. Folder Descriptions

-   `app/`: Contains the main application code.
    -   `api/`: Defines API routes and their handlers.
        -   `routes/`: Individual route files for different API endpoints.
    -   `core/`: Core application utilities (config, logging, exceptions).
    -   `schemas/`: Pydantic models for request/response validation.
    -   `db/`: Database models, session management, and repository interfaces.
    -   `services/`: Business logic layer.
    -   `ml/`: Machine learning model loading, preprocessing, and inference logic.
-   `tests/`: Unit and integration tests for the backend.
-   `storage/`: Stores uploaded datasets and ML model artifacts.
-   `requirements.txt`: Lists project dependencies.
-   `.env.example`: Example environment variables for configuration.
-   `.gitignore`: Specifies files and directories to be ignored by Git.

## 3. Python Version Requirements

Python 3.11 or 3.12 is required.

## 4. Local Development Setup

### 4.1. Virtual Environment

1.  Navigate to the `backend/` directory:
    ```bash
    cd backend
    ```
2.  Create a virtual environment:
    ```bash
    # macOS/Linux
    python3 -m venv .venv
    # Windows
    python -m venv .venv
    ```
3.  Activate the virtual environment:
    ```bash
    # macOS/Linux
    source .venv/bin/activate
    # Windows
    .venv\Scripts\activate
    ```

### 4.2. Install Dependencies

With the virtual environment activated, install the required packages:
```bash
pip install -r requirements.txt
```

### 4.3. Environment Configuration

1.  Copy the example environment file:
    ```bash
    cp .env.example .env
    ```
2.  Edit the `.env` file to configure application settings, database URL, storage paths, CORS origins, and ML parameters as needed. For local development, the defaults are usually sufficient.

## 5. Running the Backend

With the virtual environment activated and dependencies installed, start the Uvicorn development server:
```bash
uvicorn app.main:app --reload
```
The server will typically run on `http://127.0.0.1:8000`.

## 6. API Documentation

Interactive API documentation (Swagger UI) is available at:
`http://127.0.0.1:8000/docs`

## 7. Running Tests

To run the test suite:
```bash
pytest
```
This command will discover and execute all tests in the `backend/tests/` directory.

## 8. Workflow Examples

### 8.1. Uploading a Dataset

Send a POST request to `/api/v1/datasets/upload` with a CSV file.

Example using `curl`:
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/datasets/upload" \
     -F "file=@/path/to/your/dataset.csv"
```

### 8.2. Performing a Prediction

Send a POST request to `/api/v1/predictions/analyze` with a dataset identifier obtained from the upload response.

Example using `curl`:
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/predictions/analyze" \
     -H "Content-Type: application/json" \
     -d '{"dataset_id": "your_dataset_id_here"}'
```

## 9. Mock Mode vs. Real Model Mode

By default, the backend runs in `MOCK_INFERENCE_MODE=true`. This allows the API to function without requiring trained ML artifacts. Mock predictions are clearly indicated in the responses.

To enable real model inference:
1.  Ensure you have trained PyTorch model artifacts (e.g., `.pt` files for the model, and associated preprocessing files like scalers) placed in the directory specified by `MODEL_ARTIFACTS_DIR` (default: `backend/storage/ml_models`).
2.  Set `MOCK_INFERENCE_MODE=false` in your `.env` file.
3.  Restart the Uvicorn server.

## 10. Configuring Trained Model Artifacts

Place your trained PyTorch model files and any necessary preprocessing artifacts (e.g., scalers, feature mappings) into the directory specified by `MODEL_ARTIFACTS_DIR`. The ML components will attempt to load these upon startup. Ensure the filenames and structure match what the `ml/model_loader.py` expects.

## 11. Known Limitations

-   This backend is designed for local development. Production deployment requires separate infrastructure.
-   Real ML model inference requires pre-trained artifacts to be placed in the correct directory.
-   The dataset upload currently only supports CSV files.
-   Error handling and reporting can be further enhanced.
-   Advanced features like real-time streaming analysis are not included.
