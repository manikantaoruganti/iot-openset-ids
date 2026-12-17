from typing import Generic, List, TypeVar, Optional

from pydantic import BaseModel

T = TypeVar("T")

class ErrorResponse(BaseModel):
    message: str
    detail: Optional[str] = None
    status_code: int

class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    skip: int
    limit: int

class BaseResponse(BaseModel):
    message: str
