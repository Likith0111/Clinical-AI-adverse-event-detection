"""
Batch Processing module for patient record batches.

This module handles batch-level operations including validation,
size enforcement, and orchestration of patient analysis.
"""

import logging
from datetime import datetime, timezone
from typing import Optional

from app.schemas import (
    BatchRequest,
    BatchResponse,
    PatientResult,
    AdverseEventStatus
)
from app.decision_engine import ClinicalDecisionEngine, decision_engine
from app.audit_logger import audit_logger

logger = logging.getLogger(__name__)


class BatchProcessor:
    """
    Batch processor for clinical adverse event analysis.
    
    Handles batch-level validation, processing, and result aggregation
    with comprehensive audit logging.
    """
    
    MAX_BATCH_SIZE = 10
    
    def __init__(
        self,
        engine: Optional[ClinicalDecisionEngine] = None,
        max_batch_size: int = MAX_BATCH_SIZE
    ):
        """
        Initialize the batch processor.
        
        Args:
            engine: Clinical decision engine. Uses global instance if None.
            max_batch_size: Maximum allowed batch size (default: 10)
        """
        self.engine = engine or decision_engine
        self.max_batch_size = max_batch_size
    
    def validate_batch(self, request: BatchRequest) -> tuple[bool, Optional[str]]:
        """
        Validate a batch request.
        
        Args:
            request: Batch request to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check batch size
        if len(request.patients) > self.max_batch_size:
            return False, f"Batch size {len(request.patients)} exceeds maximum of {self.max_batch_size}"
        
        if len(request.patients) == 0:
            return False, "Batch must contain at least one patient"
        
        # Check for duplicate patient IDs
        patient_ids = [p.patient_id for p in request.patients]
        if len(patient_ids) != len(set(patient_ids)):
            return False, "Duplicate patient IDs detected in batch"
        
        # Validate batch_id
        if not request.batch_id or not request.batch_id.strip():
            return False, "batch_id is required"
        
        return True, None
    
    async def process_batch(
        self,
        request: BatchRequest,
        user_id: Optional[str] = None,
        parallel: bool = True
    ) -> BatchResponse:
        """
        Process a batch of patient records.
        
        Args:
            request: Batch request containing patient records
            user_id: User ID for audit logging (optional)
            parallel: Whether to process patients in parallel
            
        Returns:
            Batch response with all patient results
            
        Raises:
            ValueError: If batch validation fails
        """
        start_time = datetime.now(timezone.utc)
        
        # Validate batch
        is_valid, error_message = self.validate_batch(request)
        if not is_valid:
            logger.error(f"Batch validation failed: {error_message}")
            audit_logger.log_error(
                batch_id=request.batch_id,
                error_type="validation_error",
                error_message=error_message
            )
            raise ValueError(error_message)
        
        # Log batch start
        audit_logger.log_batch_start(
            batch_id=request.batch_id,
            patient_count=len(request.patients),
            user_id=user_id
        )
        
        logger.info(
            f"Processing batch {request.batch_id} with "
            f"{len(request.patients)} patients"
        )
        
        # Process all patients
        try:
            results = await self.engine.analyze_batch(
                patients=request.patients,
                batch_id=request.batch_id,
                parallel=parallel
            )
        except Exception as e:
            logger.error(f"Batch processing failed: {e}")
            audit_logger.log_error(
                batch_id=request.batch_id,
                error_type="processing_error",
                error_message=str(e)
            )
            raise
        
        # Calculate statistics
        adverse_count = sum(
            1 for r in results 
            if r.adverse_event == AdverseEventStatus.ADVERSE
        )
        
        total_time = (
            datetime.now(timezone.utc) - start_time
        ).total_seconds() * 1000
        
        # Log batch completion
        audit_logger.log_batch_complete(
            batch_id=request.batch_id,
            total_patients=len(results),
            adverse_count=adverse_count,
            total_time_ms=total_time
        )
        
        logger.info(
            f"Batch {request.batch_id} complete: "
            f"{adverse_count}/{len(results)} adverse events detected "
            f"in {total_time:.2f}ms"
        )
        
        return BatchResponse(
            batch_id=request.batch_id,
            results=results
        )
    
    def get_batch_statistics(
        self,
        response: BatchResponse
    ) -> dict:
        """
        Calculate statistics for a batch response.
        
        Args:
            response: Batch response to analyze
            
        Returns:
            Dictionary containing batch statistics
        """
        results = response.results
        
        adverse_count = sum(
            1 for r in results 
            if r.adverse_event == AdverseEventStatus.ADVERSE
        )
        
        action_counts = {}
        for result in results:
            action = result.recommended_action.value
            action_counts[action] = action_counts.get(action, 0) + 1
        
        confidence_scores = [r.confidence_score for r in results]
        avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0
        
        return {
            "batch_id": response.batch_id,
            "total_patients": len(results),
            "adverse_events": adverse_count,
            "non_adverse_events": len(results) - adverse_count,
            "adverse_rate": adverse_count / len(results) if results else 0,
            "action_breakdown": action_counts,
            "average_confidence": round(avg_confidence, 3),
            "min_confidence": min(confidence_scores) if confidence_scores else 0,
            "max_confidence": max(confidence_scores) if confidence_scores else 0
        }


# Global batch processor instance
batch_processor = BatchProcessor()
