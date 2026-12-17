from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse

class CustomException(Exception):
    """
    Custom exception class for application-specific errors.
    """
    def __init__(self, message: str, status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR, detail: str = None):
        self.message = message
        self.status_code = status_code
        self.detail = detail if detail is not None else message
        super().__init__(self.message)

async def custom_exception_handler(request: Request, exc: CustomException):
    """
    Handles CustomException and returns a standardized JSON error response.
    """
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "message": exc.message,
            "detail": exc.detail,
            "status_code": exc.status_code,
        },
    )

# Example of how to raise a custom exception:
# raise CustomException("Resource not found", status_code=status.HTTP_404_NOT_FOUND)
# raise CustomException("Invalid input data", status_code=status.HTTP_400_BAD_REQUEST, detail="Specific reason for invalid data")
