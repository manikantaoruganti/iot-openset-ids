from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class MissingValueSummary(BaseModel):
    column: str
    missing_count: int
    missing_percentage: float

class DatasetInfo(BaseModel):
    model_config = {"protected_namespaces": ()}
    dataset_id: str
    filename: str
    row_count: int
    column_count: int
    columns: List[str]
    missing_values: List[MissingValueSummary]
    created_at: Optional[str] = None

class DatasetValidationStatus(BaseModel):
    is_valid: bool
    status: str # e.g., "valid", "malformed", "empty", "unsupported"
    error_message: Optional[str] = None

class DatasetUploadResponse(BaseModel):
    model_config = {"protected_namespaces": ()}
    dataset_id: str
    filename: str
    row_count: int
    column_count: int
    columns: List[str]
    missing_values: List[MissingValueSummary]
    validation_status: DatasetValidationStatus
    message: str

class DatasetRegisterRequest(BaseModel):
    filename: str = Field(..., description="Local CSV filename within allowed directories (e.g. 'test_sample.csv', 'test.csv', 'validation.csv', 'train.csv')")
    split_name: Optional[str] = Field("test", description="Dataset split (train, validation, test)")

class DatasetValidationRequest(BaseModel):
    dataset_id: str = Field(..., description="The ID of the dataset to validate.")

class DatasetValidationResponse(BaseModel):
    model_config = {"protected_namespaces": ()}
    dataset_id: str
    filename: Optional[str] = None
    validation_status: DatasetValidationStatus
    message: str
