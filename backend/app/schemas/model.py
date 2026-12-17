from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class ModelInfo(BaseModel):
    model_config = {"protected_namespaces": ()}

    model_id: str
    name: str
    version: str
    description: Optional[str] = None
    task: str = "classification" # e.g., "classification", "anomaly_detection"
    supported_input_format: str = "csv"
    availability: str = "available" # e.g., "available", "loading_error", "not_configured"
    architecture: Optional[str] = "PyTorch MLP + Benign-Manifold Autoencoder Rejection"
    status: Optional[str] = "Active"
    loading_error: Optional[str] = None
    evaluation_available: bool = False
    is_mock: bool = False
    metadata: Optional[Dict[str, Any]] = None
    metrics: Optional[Dict[str, Any]] = None
    confusion_matrix: Optional[Dict[str, Any]] = None
    trained_at: Optional[str] = None
    created_at: str
