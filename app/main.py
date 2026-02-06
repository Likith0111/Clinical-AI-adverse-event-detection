"""
FastAPI Application Entry Point.

This module initializes and configures the FastAPI application
for the clinical decision support system.
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.api import router
from app.schemas import ErrorResponse
from app import __version__

# Configure logging
logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.
    
    Handles startup and shutdown events for the application.
    """
    # Startup
    logger.info(f"Starting Adverse Event AI v{__version__}")
    logger.info(f"Environment: {os.environ.get('ENVIRONMENT', 'development')}")
    
    # Log configuration
    from app.llm_engine import llm_engine
    llm_status = llm_engine.get_provider_status()
    logger.info(f"LLM Provider: {llm_status['provider']} ({llm_status['mode']})")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Adverse Event AI")


# Create FastAPI application
app = FastAPI(
    title="Adverse Event AI",
    description="""
## Clinical Decision Support System

AI-driven analysis of patient-reported post-procedure symptoms
for adverse event detection.

### Features
- Batch processing of up to 10 patient records
- LLM-powered clinical reasoning
- Structured adverse event classification
- Confidence scoring
- Audit logging

### Disclaimer
This system is for **clinical decision support only**. It is not intended
to replace clinical judgment or serve as a diagnostic tool. All decisions
should be reviewed by qualified healthcare professionals.

### Authentication
This API uses Bearer token authentication. Include your token in the
Authorization header:
```
Authorization: Bearer <your-token>
```

For demo purposes, the following tokens are available:
- `demo-token-admin` - Administrator access
- `demo-token-clinician` - Clinician access
- `demo-token-nurse` - Nurse access
- `demo-token-analyst` - Analyst access
    """,
    version=__version__,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# Configure CORS
cors_origins = os.environ.get("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
) -> JSONResponse:
    """Handle Pydantic validation errors."""
    logger.warning(f"Validation error: {exc.errors()}")
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "validation_error",
            "message": "Request validation failed",
            "details": {"errors": exc.errors()}
        }
    )


@app.exception_handler(ValidationError)
async def pydantic_exception_handler(
    request: Request,
    exc: ValidationError
) -> JSONResponse:
    """Handle Pydantic model validation errors."""
    logger.warning(f"Model validation error: {exc.errors()}")
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "validation_error",
            "message": "Data validation failed",
            "details": {"errors": exc.errors()}
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(
    request: Request,
    exc: Exception
) -> JSONResponse:
    """Handle unexpected exceptions."""
    logger.error(f"Unexpected error: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "internal_error",
            "message": "An unexpected error occurred",
            "details": None
        }
    )


# Include API router
app.include_router(router, prefix="/api/v1", tags=["Clinical Analysis"])


# Root endpoint
@app.get("/", tags=["Root"])
async def root() -> dict:
    """Root endpoint with API information."""
    return {
        "name": "Adverse Event AI",
        "version": __version__,
        "description": "Clinical decision support for post-procedure adverse event detection",
        "documentation": "/docs",
        "health": "/api/v1/health",
        "disclaimer": (
            "This system is for clinical decision support only. "
            "Not intended as a diagnostic tool."
        )
    }


# Health check at root level (for load balancers)
@app.get("/health", tags=["Health"])
async def root_health() -> dict:
    """Root-level health check for load balancers."""
    return {"status": "healthy", "version": __version__}


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=os.environ.get("HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT", 8000)),
        reload=os.environ.get("ENVIRONMENT", "development") == "development"
    )
