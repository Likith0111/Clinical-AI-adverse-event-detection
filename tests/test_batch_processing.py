"""
Unit tests for batch processing functionality.

Tests cover batch validation, processing, and edge cases.
"""

import pytest
from unittest.mock import AsyncMock, patch
import sys
import os

# Add app to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.schemas import (
    BatchRequest,
    BatchResponse,
    PatientRecord,
    PatientResult,
    VitalSigns,
    AdverseEventStatus,
    RecommendedAction
)
from app.batch_processor import BatchProcessor
from app.decision_engine import ClinicalDecisionEngine
from app.llm_engine import MockLLMProvider, LLMEngine


# Test fixtures
@pytest.fixture
def sample_patient():
    """Create a sample patient record."""
    return PatientRecord(
        patient_id="TEST001",
        procedure="Test Procedure",
        procedure_date="2026-02-01",
        symptoms_reported=["mild pain", "minor swelling"],
        symptom_onset="24 hours post-procedure",
        vitals=VitalSigns(
            temperature=98.6,
            heart_rate=72,
            blood_pressure="120/80"
        )
    )


@pytest.fixture
def adverse_patient():
    """Create a patient with adverse symptoms."""
    return PatientRecord(
        patient_id="TEST002",
        procedure="Appendectomy",
        procedure_date="2026-02-01",
        symptoms_reported=["severe pain", "fever", "vomiting"],
        symptom_onset="12 hours post-procedure",
        vitals=VitalSigns(
            temperature=102.5,
            heart_rate=115,
            blood_pressure="118/74"
        )
    )


@pytest.fixture
def critical_patient():
    """Create a patient with critical symptoms."""
    return PatientRecord(
        patient_id="TEST003",
        procedure="Hip Replacement",
        procedure_date="2026-02-01",
        symptoms_reported=["shortness of breath", "chest pain"],
        symptom_onset="36 hours post-procedure",
        vitals=VitalSigns(
            temperature=99.2,
            heart_rate=125,
            blood_pressure="90/60"
        )
    )


@pytest.fixture
def batch_processor():
    """Create a batch processor with mock LLM."""
    mock_llm = LLMEngine(provider=MockLLMProvider())
    engine = ClinicalDecisionEngine(llm=mock_llm)
    return BatchProcessor(engine=engine)


class TestBatchValidation:
    """Tests for batch validation logic."""
    
    def test_valid_batch(self, batch_processor, sample_patient):
        """Test validation of a valid batch."""
        request = BatchRequest(
            batch_id="test_batch",
            patients=[sample_patient]
        )
        
        is_valid, error = batch_processor.validate_batch(request)
        
        assert is_valid is True
        assert error is None
    
    def test_batch_exceeds_max_size(self, batch_processor, sample_patient):
        """Test validation rejects batches larger than max size."""
        patients = [
            PatientRecord(
                patient_id=f"P{i:03d}",
                procedure="Test",
                procedure_date="2026-02-01",
                symptoms_reported=["pain"],
                symptom_onset="24 hours"
            )
            for i in range(11)
        ]
        
        request = BatchRequest(
            batch_id="test_batch",
            patients=patients
        )
        
        is_valid, error = batch_processor.validate_batch(request)
        
        assert is_valid is False
        assert "exceeds maximum" in error
    
    def test_duplicate_patient_ids(self, batch_processor):
        """Test validation rejects duplicate patient IDs."""
        patients = [
            PatientRecord(
                patient_id="DUPLICATE",
                procedure="Test",
                procedure_date="2026-02-01",
                symptoms_reported=["pain"],
                symptom_onset="24 hours"
            )
            for _ in range(2)
        ]
        
        request = BatchRequest(
            batch_id="test_batch",
            patients=patients
        )
        
        is_valid, error = batch_processor.validate_batch(request)
        
        assert is_valid is False
        assert "Duplicate" in error
    
    def test_empty_batch_id(self, batch_processor, sample_patient):
        """Test validation rejects empty batch_id."""
        request = BatchRequest(
            batch_id="   ",
            patients=[sample_patient]
        )
        
        is_valid, error = batch_processor.validate_batch(request)
        
        assert is_valid is False
        assert "batch_id" in error


class TestBatchProcessing:
    """Tests for batch processing functionality."""
    
    @pytest.mark.asyncio
    async def test_process_single_patient(self, batch_processor, sample_patient):
        """Test processing a batch with one patient."""
        request = BatchRequest(
            batch_id="test_batch",
            patients=[sample_patient]
        )
        
        response = await batch_processor.process_batch(request)
        
        assert response.batch_id == "test_batch"
        assert len(response.results) == 1
        assert response.results[0].patient_id == "TEST001"
    
    @pytest.mark.asyncio
    async def test_process_multiple_patients(self, batch_processor, sample_patient, adverse_patient):
        """Test processing a batch with multiple patients."""
        request = BatchRequest(
            batch_id="test_batch",
            patients=[sample_patient, adverse_patient]
        )
        
        response = await batch_processor.process_batch(request)
        
        assert len(response.results) == 2
        patient_ids = [r.patient_id for r in response.results]
        assert "TEST001" in patient_ids
        assert "TEST002" in patient_ids
    
    @pytest.mark.asyncio
    async def test_adverse_detection(self, batch_processor, adverse_patient):
        """Test that adverse events are detected correctly."""
        request = BatchRequest(
            batch_id="test_batch",
            patients=[adverse_patient]
        )
        
        response = await batch_processor.process_batch(request)
        
        result = response.results[0]
        assert result.adverse_event == AdverseEventStatus.ADVERSE
        assert result.confidence_score > 0.5
    
    @pytest.mark.asyncio
    async def test_non_adverse_detection(self, batch_processor, sample_patient):
        """Test that non-adverse cases are classified correctly."""
        request = BatchRequest(
            batch_id="test_batch",
            patients=[sample_patient]
        )
        
        response = await batch_processor.process_batch(request)
        
        result = response.results[0]
        assert result.adverse_event == AdverseEventStatus.NOT_ADVERSE
        assert result.recommended_action == RecommendedAction.MONITOR_ONLY
    
    @pytest.mark.asyncio
    async def test_critical_patient_hospital_admission(self, batch_processor, critical_patient):
        """Test that critical patients get hospital admission recommendation."""
        request = BatchRequest(
            batch_id="test_batch",
            patients=[critical_patient]
        )
        
        response = await batch_processor.process_batch(request)
        
        result = response.results[0]
        assert result.adverse_event == AdverseEventStatus.ADVERSE
        assert result.recommended_action == RecommendedAction.ADMIT_TO_HOSPITAL


class TestBatchStatistics:
    """Tests for batch statistics calculation."""
    
    def test_statistics_calculation(self, batch_processor):
        """Test statistics are calculated correctly."""
        response = BatchResponse(
            batch_id="test_batch",
            results=[
                PatientResult(
                    patient_id="P001",
                    adverse_event=AdverseEventStatus.ADVERSE,
                    reason="Test reason",
                    recommended_action=RecommendedAction.ADMIT_TO_HOSPITAL,
                    confidence_score=0.9
                ),
                PatientResult(
                    patient_id="P002",
                    adverse_event=AdverseEventStatus.NOT_ADVERSE,
                    reason="Test reason",
                    recommended_action=RecommendedAction.MONITOR_ONLY,
                    confidence_score=0.85
                ),
                PatientResult(
                    patient_id="P003",
                    adverse_event=AdverseEventStatus.ADVERSE,
                    reason="Test reason",
                    recommended_action=RecommendedAction.OFFICE_VISIT_REQUIRED,
                    confidence_score=0.8
                )
            ]
        )
        
        stats = batch_processor.get_batch_statistics(response)
        
        assert stats["total_patients"] == 3
        assert stats["adverse_events"] == 2
        assert stats["non_adverse_events"] == 1
        assert stats["adverse_rate"] == pytest.approx(0.667, rel=0.01)
        assert stats["average_confidence"] == pytest.approx(0.85, rel=0.01)


class TestEdgeCases:
    """Tests for edge cases and error handling."""
    
    def test_patient_without_vitals(self, batch_processor):
        """Test processing patient without vital signs."""
        patient = PatientRecord(
            patient_id="NO_VITALS",
            procedure="Test Procedure",
            procedure_date="2026-02-01",
            symptoms_reported=["mild discomfort"],
            symptom_onset="48 hours post-procedure"
        )
        
        request = BatchRequest(
            batch_id="test_batch",
            patients=[patient]
        )
        
        is_valid, _ = batch_processor.validate_batch(request)
        assert is_valid is True
    
    def test_patient_with_empty_symptoms(self, batch_processor):
        """Test processing patient with no symptoms."""
        patient = PatientRecord(
            patient_id="NO_SYMPTOMS",
            procedure="Test Procedure",
            procedure_date="2026-02-01",
            symptoms_reported=[],
            symptom_onset="24 hours post-procedure",
            vitals=VitalSigns(temperature=98.6, heart_rate=72)
        )
        
        request = BatchRequest(
            batch_id="test_batch",
            patients=[patient]
        )
        
        is_valid, _ = batch_processor.validate_batch(request)
        assert is_valid is True
    
    @pytest.mark.asyncio
    async def test_parallel_vs_sequential_processing(self, batch_processor):
        """Test that parallel and sequential processing produce same results."""
        patients = [
            PatientRecord(
                patient_id=f"P{i:03d}",
                procedure="Test",
                procedure_date="2026-02-01",
                symptoms_reported=["mild pain"],
                symptom_onset="24 hours"
            )
            for i in range(5)
        ]
        
        request = BatchRequest(batch_id="test", patients=patients)
        
        parallel_response = await batch_processor.process_batch(
            request, parallel=True
        )
        sequential_response = await batch_processor.process_batch(
            request, parallel=False
        )
        
        assert len(parallel_response.results) == len(sequential_response.results)


class TestSchemaValidation:
    """Tests for Pydantic schema validation."""
    
    def test_invalid_date_format(self):
        """Test that invalid date format is rejected."""
        with pytest.raises(ValueError):
            PatientRecord(
                patient_id="TEST",
                procedure="Test",
                procedure_date="02-01-2026",  # Wrong format
                symptoms_reported=["pain"],
                symptom_onset="24 hours"
            )
    
    def test_temperature_out_of_range(self):
        """Test that invalid temperature is rejected."""
        with pytest.raises(ValueError):
            VitalSigns(temperature=150.0)  # Too high
    
    def test_heart_rate_out_of_range(self):
        """Test that invalid heart rate is rejected."""
        with pytest.raises(ValueError):
            VitalSigns(heart_rate=300)  # Too high
    
    def test_confidence_score_bounds(self):
        """Test confidence score must be between 0 and 1."""
        with pytest.raises(ValueError):
            PatientResult(
                patient_id="TEST",
                adverse_event=AdverseEventStatus.ADVERSE,
                reason="Test",
                recommended_action=RecommendedAction.MONITOR_ONLY,
                confidence_score=1.5  # Out of range
            )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
