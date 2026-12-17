from typing import List, Dict, Any, Optional

from pydantic import BaseModel, Field

class AnalyticsOverviewResponse(BaseModel):
    model_config = {"protected_namespaces": ()}

    total_analyses: int
    completed_analyses: int = 0
    partially_completed_analyses: int = 0
    in_progress_analyses: int = 0
    failed_analyses: int = 0
    known_attack_count: int
    potential_unknown_count: int
    normal_count: int
    model_usage_counts: Dict[str, int] # e.g., {"IoT_Sentinel_MLP_1-0": 4}

class AttackDistributionItem(BaseModel):
    attack_type: str
    count: int
    percentage: float

class AttackDistributionResponse(BaseModel):
    total_known_attacks: int
    distributions: List[AttackDistributionItem]

class AnalysisHistoryItem(BaseModel):
    model_config = {"protected_namespaces": ()}

    analysis_id: str
    dataset_id: str
    dataset_filename: Optional[str] = "N/A"
    model_id: str
    model_version: str
    status: str = "completed"
    prediction_category: str # "normal", "known_attack", "potential_unknown_attack"
    total_flows: Optional[int] = 0
    total_rows: Optional[int] = None
    processed_rows: Optional[int] = 0
    failed_rows: Optional[int] = 0
    progress_percent: Optional[float] = 100.0
    error_message: Optional[str] = None
    known_attacks: Optional[int] = 0
    unseen_rejected: Optional[int] = 0
    normal_flows: Optional[int] = 0
    timestamp: str # ISO format

class HistoryResponse(BaseModel):
    analyses: List[AnalysisHistoryItem]
    total: int
