from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class PredictionRequest(BaseModel):
    dataset_id: str = Field(..., description="The ID of the dataset to analyze.")
    max_rows: Optional[int] = Field(None, ge=1, description="Optional maximum number of rows to analyze.")


class PredictionResponse(BaseModel):
    analysis_id: str
    status: str = "queued"
    total_rows: Optional[int] = None
    processed_rows: int = 0
    failed_rows: int = 0
    progress_percent: float = 0.0
    message: str


class AnalysisStatusResponse(BaseModel):
    model_config = {"protected_namespaces": ()}
    analysis_id: str
    dataset_id: str
    model_id: str
    status: str
    total_rows: Optional[int] = None
    processed_rows: int = 0
    failed_rows: int = 0
    progress_percent: float = 0.0
    error_message: Optional[str] = None
    prediction_summary: Dict[str, Any] = {}
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    updated_at: Optional[str] = None
    timestamp: Optional[str] = None

class PredictionResult(BaseModel):
    model_config = {"protected_namespaces": ()}
    label: str
    category: str # "normal", "known_attack", "potential_unknown_attack", "unavailable"
    status: Optional[str] = "Normal"
    confidence_score: Optional[float] = None
    confidence: Optional[float] = None
    reconstruction_error: Optional[float] = None
    rejection_reason: Optional[str] = None
    model_version: str = "1.0"
    timestamp: Optional[str] = None

class PredictionSummary(BaseModel):
    total_samples: int
    normal_count: int
    known_attack_count: int
    potential_unknown_count: int
    unavailable_count: int = 0
    attacks: Optional[Dict[str, int]] = None

class FlowPredictionItem(BaseModel):
    model_config = {"protected_namespaces": ()}
    flow_id: str
    flow_index: int
    prediction: str
    category: str
    status: str
    confidence: float
    reconstruction_error: Optional[float] = None
    rejection_reason: Optional[str] = None
    protocol: Optional[str] = "TCP"
    duration: Optional[float] = 0.0
    rate: Optional[float] = 0.0
    features_summary: Optional[Dict[str, Any]] = None
    timestamp: Optional[str] = None

class FlowPredictionListResponse(BaseModel):
    items: List[FlowPredictionItem]
    total: int
    skip: int
    limit: int
    sort_by: str = "flow_index"
    sort_order: str = "asc"

class PredictionAnalysisResult(BaseModel):
    model_config = {"protected_namespaces": ()}
    analysis_id: str
    dataset_id: str
    dataset_summary: Dict[str, Any]
    model_info: Dict[str, Any]
    predictions: List[Dict[str, Any]] = []
    summary: PredictionSummary
    timestamp: Optional[str] = None
