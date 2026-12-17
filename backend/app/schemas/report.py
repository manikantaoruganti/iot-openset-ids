from typing import List, Dict, Any, Optional

from pydantic import BaseModel, Field

class ReportResponse(BaseModel):
    model_config = {"protected_namespaces": ()}

    analysis_id: str
    dataset_summary: Dict[str, Any]
    model_metadata: Dict[str, Any]
    prediction_summary: Dict[str, Any]
    inference_statistics: Optional[Dict[str, Any]] = None
    evaluation_metrics: Dict[str, Any] # Genuine offline/labeled evaluation metrics or explicit status when unlabeled
    timestamp: str # ISO format
