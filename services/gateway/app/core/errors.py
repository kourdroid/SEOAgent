import traceback
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.core.logging import logger

async def global_exception_handler(request: Request, exc: Exception):
    """
    Catch-all exception handler to ensure standard JSON error structures are returned
    and errors are properly logged with context.
    """
    logger.error(
        f"Unhandled Server Error: {str(exc)}", 
        exc_info=(type(exc), exc, exc.__traceback__)
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "message": "An unexpected error occurred. Please try again later.",
            "details": None
        }
    )

async def validation_exception_handler(request: Request, exc: RequestValidationError | ValidationError):
    """
    Handler for Pydantic validation errors
    """
    logger.warning(f"Validation Error mapping request data: {exc}")
    
    # Extract just the useful parts of the Pydantic error
    if isinstance(exc, RequestValidationError):
        errors = exc.errors()
    else:
        errors = exc.errors()
        
    formatted_errors = [{"loc": e.get("loc"), "msg": e.get("msg"), "type": e.get("type")} for e in errors]
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Validation Error",
            "message": "The request payload is invalid.",
            "details": formatted_errors
        }
    )

class BaseAPIException(Exception):
    def __init__(self, message: str, status_code: int = 400, details: any = None):
        self.message = message
        self.status_code = status_code
        self.details = details

async def custom_api_exception_handler(request: Request, exc: BaseAPIException):
    """
    Handler for custom defined API exceptions.
    """
    logger.warning(f"API Exception ({exc.status_code}): {exc.message}")
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "API Error",
            "message": exc.message,
            "details": exc.details
        }
    )
