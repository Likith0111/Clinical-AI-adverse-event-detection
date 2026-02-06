"""
API request and response handlers.

This module contains the API endpoint handlers for the
clinical decision support system.
"""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query

from app.schemas import (
    BatchRequest,
    BatchResponse,
    HealthResponse,
    ErrorResponse
)
from app.batch_processor import batch_processor, BatchProcessor
from app.auth import User, get_current_user, require_analyze
from app.llm_engine import llm_engine
from app import __version__

logger = logging.getLogger(__name__)

# Create API router
router = APIRouter()


@router.post(
    "/analyze",
    response_model=BatchResponse,
    responses={
        200: {"description": "Batch analysis completed successfully"},
        400: {"model": ErrorResponse, "description": "Invalid request"},
        401: {"model": ErrorResponse, "description": "Authentication required"},
        403: {"model": ErrorResponse, "description": "Permission denied"},
        422: {"model": ErrorResponse, "description": "Validation error"},
        500: {"model": ErrorResponse, "description": "Internal server error"}
    },
    summary="Analyze patient batch for adverse events",
    description="""
    Analyze a batch of patient records for post-procedure adverse events.
    
    **Input Requirements:**
    - batch_id: Unique identifier for this batch
    - patients: Array of 1-10 patient records
    
    **Each patient record requires:**
    - patient_id: Unique patient identifier
    - procedure: Name of the medical procedure
    - procedure_date: Date of procedure (YYYY-MM-DD)
    - symptoms_reported: List of reported symptoms
    - symptom_onset: Time since procedure when symptoms began
    - vitals: (Optional) Patient vital signs
    
    **Returns:**
    - Adverse event classification for each patient
    - Clinical reasoning
    - Recommended action
    - Confidence score
    """
)
async def analyze_batch(
    request: BatchRequest,
    user: User = Depends(require_analyze),
    parallel: bool = Query(
        default=True,
        description="Process patients in parallel"
    )
) -> BatchResponse:
    """
    Process a batch of patient records for adverse event detection.
    
    Args:
        request: Batch request containing patient records
        user: Authenticated user (injected by dependency)
        parallel: Whether to process patients in parallel
        
    Returns:
        Batch response with analysis results
    """
    logger.info(
        f"Received batch {request.batch_id} from user {user.username} "
        f"with {len(request.patients)} patients"
    )
    
    try:
        response = await batch_processor.process_batch(
            request=request,
            user_id=user.user_id,
            parallel=parallel
        )
        return response
        
    except ValueError as e:
        logger.warning(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Processing error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during batch processing"
        )


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check endpoint",
    description="Check the health status of the API and its dependencies."
)
async def health_check() -> HealthResponse:
    """
    Check API health status.
    
    Returns:
        Health status including LLM engine availability
    """
    llm_status = llm_engine.get_provider_status()
    
    return HealthResponse(
        status="healthy",
        version=__version__,
        llm_status=f"{llm_status['provider']} ({llm_status['mode']})"
    )


@router.get(
    "/info",
    summary="API information",
    description="Get information about the API and its configuration."
)
async def api_info(
    user: User = Depends(get_current_user)
) -> dict:
    """
    Get API information and configuration.
    
    Args:
        user: Authenticated user (injected by dependency)
        
    Returns:
        API configuration information
    """
    llm_status = llm_engine.get_provider_status()
    
    return {
        "name": "Adverse Event AI",
        "version": __version__,
        "description": "Clinical decision support for post-procedure adverse event detection",
        "max_batch_size": BatchProcessor.MAX_BATCH_SIZE,
        "llm_provider": llm_status["provider"],
        "llm_mode": llm_status["mode"],
        "user": {
            "username": user.username,
            "role": user.role.value
        },
        "supported_actions": [
            "ADMIT_TO_HOSPITAL",
            "OFFICE_VISIT_REQUIRED",
            "TELEHEALTH_FOLLOW_UP",
            "ADDITIONAL_MEDICATION_NEEDED",
            "MONITOR_ONLY"
        ],
        "disclaimer": (
            "This system is for clinical decision support only. "
            "It is not intended to replace clinical judgment or "
            "serve as a diagnostic tool."
        )
    }


@router.post(
    "/analyze/single",
    response_model=BatchResponse,
    summary="Analyze single patient",
    description="Convenience endpoint for analyzing a single patient record."
)
async def analyze_single(
    request: BatchRequest,
    user: User = Depends(require_analyze)
) -> BatchResponse:
    """
    Process a single patient record.
    
    This is a convenience wrapper around the batch endpoint
    for single-patient analysis.
    
    Args:
        request: Batch request (should contain exactly 1 patient)
        user: Authenticated user (injected by dependency)
        
    Returns:
        Batch response with single patient result
    """
    if len(request.patients) != 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Single patient endpoint requires exactly 1 patient"
        )
    
    return await analyze_batch(request, user, parallel=False)
