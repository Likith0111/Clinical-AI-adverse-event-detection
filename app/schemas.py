"""
Pydantic models for request/response validation.

This module defines all data structures used throughout the application,
ensuring strict type validation and data integrity.
"""

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class AdverseEventStatus(str, Enum):
    """Enum for adverse event classification."""
    ADVERSE = "ADVERSE"
    NOT_ADVERSE = "NOT_ADVERSE"


class RecommendedAction(str, Enum):
    """Enum for recommended clinical actions."""
    ADMIT_TO_HOSPITAL = "ADMIT_TO_HOSPITAL"
    OFFICE_VISIT_REQUIRED = "OFFICE_VISIT_REQUIRED"
    TELEHEALTH_FOLLOW_UP = "TELEHEALTH_FOLLOW_UP"
    ADDITIONAL_MEDICATION_NEEDED = "ADDITIONAL_MEDICATION_NEEDED"
    MONITOR_ONLY = "MONITOR_ONLY"


class VitalSigns(BaseModel):
    """Patient vital signs model."""
    temperature: Optional[float] = Field(
        None,
        description="Body temperature in Fahrenheit",
        ge=90.0,
        le=110.0
    )
    heart_rate: Optional[int] = Field(
        None,
        description="Heart rate in beats per minute",
        ge=30,
        le=250
    )
    blood_pressure: Optional[str] = Field(
        None,
        description="Blood pressure as 'systolic/diastolic'"
    )
    respiratory_rate: Optional[int] = Field(
        None,
        description="Respiratory rate per minute",
        ge=5,
        le=60
    )
    oxygen_saturation: Optional[float] = Field(
        None,
        description="SpO2 percentage",
        ge=50.0,
        le=100.0
    )


class PatientRecord(BaseModel):
    """Individual patient record model."""
    patient_id: str = Field(
        ...,
        description="Unique patient identifier",
        min_length=1,
        max_length=50
    )
    procedure: str = Field(
        ...,
        description="Name of the medical procedure performed",
        min_length=1,
        max_length=200
    )
    procedure_date: str = Field(
        ...,
        description="Date of the procedure (YYYY-MM-DD)"
    )
    symptoms_reported: list[str] = Field(
        ...,
        description="List of patient-reported symptoms",
        min_length=0
    )
    symptom_onset: str = Field(
        ...,
        description="Time since procedure when symptoms began"
    )
    vitals: Optional[VitalSigns] = Field(
        None,
        description="Patient vital signs if available"
    )
    medical_history: Optional[list[str]] = Field(
        None,
        description="Relevant medical history"
    )
    medications: Optional[list[str]] = Field(
        None,
        description="Current medications"
    )
    notes: Optional[str] = Field(
        None,
        description="Additional clinical notes",
        max_length=1000
    )

    @field_validator('procedure_date')
    @classmethod
    def validate_date_format(cls, v: str) -> str:
        """Validate date is in YYYY-MM-DD format."""
        import re
        if not re.match(r'^\d{4}-\d{2}-\d{2}$', v):
            raise ValueError('Date must be in YYYY-MM-DD format')
        return v


class BatchRequest(BaseModel):
    """Batch request model for processing multiple patients."""
    batch_id: str = Field(
        ...,
        description="Unique batch identifier",
        min_length=1,
        max_length=50
    )
    patients: list[PatientRecord] = Field(
        ...,
        description="Array of patient records to process",
        min_length=1,
        max_length=10
    )

    @field_validator('patients')
    @classmethod
    def validate_batch_size(cls, v: list[PatientRecord]) -> list[PatientRecord]:
        """Enforce maximum batch size of 10 patients."""
        if len(v) > 10:
            raise ValueError('Maximum batch size is 10 patients')
        return v


class PatientResult(BaseModel):
    """Result for a single patient analysis."""
    patient_id: str = Field(
        ...,
        description="Patient identifier from input"
    )
    adverse_event: AdverseEventStatus = Field(
        ...,
        description="Classification of adverse event status"
    )
    reason: str = Field(
        ...,
        description="Clinical explanation for the decision"
    )
    recommended_action: RecommendedAction = Field(
        ...,
        description="Recommended clinical action"
    )
    confidence_score: float = Field(
        ...,
        description="Confidence score between 0 and 1",
        ge=0.0,
        le=1.0
    )


class BatchResponse(BaseModel):
    """Batch response model containing all patient results."""
    batch_id: str = Field(
        ...,
        description="Batch identifier from input"
    )
    results: list[PatientResult] = Field(
        ...,
        description="Array of patient analysis results"
    )


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str = Field(..., description="Service status")
    version: str = Field(..., description="Application version")
    llm_status: str = Field(..., description="LLM engine status")


class ErrorResponse(BaseModel):
    """Error response model."""
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: Optional[dict] = Field(None, description="Additional error details")
