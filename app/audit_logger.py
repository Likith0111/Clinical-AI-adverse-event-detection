"""
Audit logging module for clinical decision tracking.

This module provides comprehensive audit logging for all clinical decisions,
ensuring traceability and compliance with healthcare regulations.
"""

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from uuid import uuid4

from app.schemas import AdverseEventStatus, RecommendedAction


class AuditLogger:
    """
    Audit logger for clinical decision support system.
    
    Logs all clinical decisions with timestamps, patient identifiers,
    and decision details for compliance and traceability.
    """
    
    def __init__(self, log_dir: str = "logs/audit"):
        """
        Initialize the audit logger.
        
        Args:
            log_dir: Directory path for storing audit logs
        """
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Configure Python logger for console output
        self.logger = logging.getLogger("audit")
        self.logger.setLevel(logging.INFO)
        
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter(
                '%(asctime)s - AUDIT - %(message)s'
            ))
            self.logger.addHandler(handler)
    
    def _get_log_file_path(self) -> Path:
        """Get the current day's log file path."""
        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        return self.log_dir / f"audit_{date_str}.jsonl"
    
    def _create_audit_entry(
        self,
        event_type: str,
        batch_id: str,
        patient_id: Optional[str] = None,
        decision: Optional[str] = None,
        action: Optional[str] = None,
        confidence: Optional[float] = None,
        reason: Optional[str] = None,
        metadata: Optional[dict] = None
    ) -> dict:
        """
        Create a standardized audit log entry.
        
        Args:
            event_type: Type of audit event
            batch_id: Batch identifier
            patient_id: Patient identifier (optional)
            decision: Adverse event decision (optional)
            action: Recommended action (optional)
            confidence: Confidence score (optional)
            reason: Clinical reasoning (optional)
            metadata: Additional metadata (optional)
            
        Returns:
            Structured audit log entry
        """
        return {
            "audit_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type,
            "batch_id": batch_id,
            "patient_id": patient_id,
            "decision": decision,
            "recommended_action": action,
            "confidence_score": confidence,
            "reason": reason,
            "metadata": metadata or {}
        }
    
    def _write_log(self, entry: dict) -> None:
        """
        Write audit entry to log file.
        
        Args:
            entry: Audit log entry to write
        """
        log_file = self._get_log_file_path()
        
        try:
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
        except IOError as e:
            self.logger.error(f"Failed to write audit log: {e}")
    
    def log_batch_start(
        self,
        batch_id: str,
        patient_count: int,
        user_id: Optional[str] = None
    ) -> None:
        """
        Log the start of batch processing.
        
        Args:
            batch_id: Batch identifier
            patient_count: Number of patients in batch
            user_id: User who initiated the request (optional)
        """
        entry = self._create_audit_entry(
            event_type="BATCH_START",
            batch_id=batch_id,
            metadata={
                "patient_count": patient_count,
                "user_id": user_id
            }
        )
        self._write_log(entry)
        self.logger.info(
            f"Batch started: {batch_id} with {patient_count} patients"
        )
    
    def log_patient_decision(
        self,
        batch_id: str,
        patient_id: str,
        decision: AdverseEventStatus,
        action: RecommendedAction,
        confidence: float,
        reason: str,
        processing_time_ms: Optional[float] = None
    ) -> None:
        """
        Log a clinical decision for a patient.
        
        Args:
            batch_id: Batch identifier
            patient_id: Patient identifier
            decision: Adverse event classification
            action: Recommended clinical action
            confidence: Confidence score
            reason: Clinical reasoning
            processing_time_ms: Time to process (optional)
        """
        entry = self._create_audit_entry(
            event_type="PATIENT_DECISION",
            batch_id=batch_id,
            patient_id=patient_id,
            decision=decision.value,
            action=action.value,
            confidence=confidence,
            reason=reason,
            metadata={"processing_time_ms": processing_time_ms}
        )
        self._write_log(entry)
        self.logger.info(
            f"Decision logged: {patient_id} - {decision.value} "
            f"(confidence: {confidence:.2f})"
        )
    
    def log_batch_complete(
        self,
        batch_id: str,
        total_patients: int,
        adverse_count: int,
        total_time_ms: float
    ) -> None:
        """
        Log batch processing completion.
        
        Args:
            batch_id: Batch identifier
            total_patients: Total patients processed
            adverse_count: Number of adverse events detected
            total_time_ms: Total processing time
        """
        entry = self._create_audit_entry(
            event_type="BATCH_COMPLETE",
            batch_id=batch_id,
            metadata={
                "total_patients": total_patients,
                "adverse_count": adverse_count,
                "non_adverse_count": total_patients - adverse_count,
                "total_time_ms": total_time_ms
            }
        )
        self._write_log(entry)
        self.logger.info(
            f"Batch complete: {batch_id} - {adverse_count}/{total_patients} "
            f"adverse events in {total_time_ms:.2f}ms"
        )
    
    def log_error(
        self,
        batch_id: str,
        error_type: str,
        error_message: str,
        patient_id: Optional[str] = None
    ) -> None:
        """
        Log an error during processing.
        
        Args:
            batch_id: Batch identifier
            error_type: Type of error
            error_message: Error description
            patient_id: Patient identifier if applicable (optional)
        """
        entry = self._create_audit_entry(
            event_type="ERROR",
            batch_id=batch_id,
            patient_id=patient_id,
            metadata={
                "error_type": error_type,
                "error_message": error_message
            }
        )
        self._write_log(entry)
        self.logger.error(
            f"Error in batch {batch_id}: {error_type} - {error_message}"
        )
    
    def log_access(
        self,
        user_id: str,
        action: str,
        resource: str,
        granted: bool
    ) -> None:
        """
        Log access control events.
        
        Args:
            user_id: User identifier
            action: Attempted action
            resource: Resource being accessed
            granted: Whether access was granted
        """
        entry = self._create_audit_entry(
            event_type="ACCESS_CONTROL",
            batch_id="N/A",
            metadata={
                "user_id": user_id,
                "action": action,
                "resource": resource,
                "granted": granted
            }
        )
        self._write_log(entry)
        status = "granted" if granted else "denied"
        self.logger.info(
            f"Access {status}: {user_id} - {action} on {resource}"
        )


# Global audit logger instance
audit_logger = AuditLogger(
    log_dir=os.environ.get("AUDIT_LOG_DIR", "logs/audit")
)
