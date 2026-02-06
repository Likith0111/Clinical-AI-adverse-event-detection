"""
Clinical Decision Engine module.

This module orchestrates the clinical decision-making process,
combining LLM analysis with validation rules and safety checks.
"""

import asyncio
import logging
from typing import Optional
from datetime import datetime, timezone

from app.schemas import (
    PatientRecord,
    PatientResult,
    AdverseEventStatus,
    RecommendedAction
)
from app.llm_engine import LLMEngine, llm_engine
from app.audit_logger import audit_logger

logger = logging.getLogger(__name__)


class ClinicalDecisionEngine:
    """
    Clinical decision engine for adverse event detection.
    
    Combines LLM-based analysis with clinical validation rules
    to ensure safe and accurate adverse event detection.
    """
    
    def __init__(self, llm: Optional[LLMEngine] = None):
        """
        Initialize the clinical decision engine.
        
        Args:
            llm: LLM engine instance. Uses global instance if None.
        """
        self.llm = llm or llm_engine
        
        # Clinical thresholds for vital signs
        self.vital_thresholds = {
            "temperature_fever": 100.4,
            "temperature_high_fever": 102.0,
            "heart_rate_tachycardia": 100,
            "heart_rate_severe": 120,
            "systolic_low": 90,
            "systolic_high": 180,
            "diastolic_high": 120,
            "oxygen_saturation_low": 92
        }
        
        # High-priority symptom keywords
        self.critical_symptoms = {
            "shortness of breath",
            "difficulty breathing",
            "chest pain",
            "severe bleeding",
            "heavy bleeding",
            "loss of consciousness",
            "unresponsive",
            "seizure",
            "stroke symptoms",
            "severe allergic reaction",
            "anaphylaxis"
        }
        
        self.urgent_symptoms = {
            "severe pain",
            "high fever",
            "persistent vomiting",
            "signs of infection",
            "pus",
            "spreading redness",
            "neurological changes",
            "numbness",
            "weakness",
            "vision changes"
        }
    
    async def analyze_patient(
        self,
        patient: PatientRecord,
        batch_id: str
    ) -> PatientResult:
        """
        Analyze a single patient for adverse events.
        
        Args:
            patient: Patient record to analyze
            batch_id: Batch identifier for audit logging
            
        Returns:
            Clinical decision result
        """
        start_time = datetime.now(timezone.utc)
        
        try:
            # Step 1: Pre-screening safety check
            safety_result = self._safety_screen(patient)
            if safety_result is not None:
                self._log_decision(
                    batch_id, patient.patient_id, safety_result,
                    start_time, "safety_screen"
                )
                return safety_result
            
            # Step 2: LLM-based analysis
            llm_result = await self.llm.analyze_patient(patient)
            
            # Step 3: Post-processing validation
            validated_result = self._validate_result(patient, llm_result)
            
            # Step 4: Log decision
            self._log_decision(
                batch_id, patient.patient_id, validated_result,
                start_time, "llm_analysis"
            )
            
            return validated_result
            
        except Exception as e:
            logger.error(f"Analysis failed for {patient.patient_id}: {e}")
            
            # Conservative fallback on error
            fallback_result = PatientResult(
                patient_id=patient.patient_id,
                adverse_event=AdverseEventStatus.ADVERSE,
                reason=f"Analysis error occurred. Conservative assessment applied for patient safety. Error: {str(e)[:100]}",
                recommended_action=RecommendedAction.OFFICE_VISIT_REQUIRED,
                confidence_score=0.5
            )
            
            audit_logger.log_error(
                batch_id=batch_id,
                error_type="analysis_error",
                error_message=str(e),
                patient_id=patient.patient_id
            )
            
            return fallback_result
    
    def _safety_screen(self, patient: PatientRecord) -> Optional[PatientResult]:
        """
        Perform safety screening for critical conditions.
        
        Bypasses LLM analysis for obviously critical cases to ensure
        immediate appropriate action recommendations.
        
        Args:
            patient: Patient record to screen
            
        Returns:
            PatientResult if critical condition detected, None otherwise
        """
        symptoms_lower = " ".join(patient.symptoms_reported).lower()
        
        # Check for critical symptoms requiring immediate attention
        for symptom in self.critical_symptoms:
            if symptom in symptoms_lower:
                return PatientResult(
                    patient_id=patient.patient_id,
                    adverse_event=AdverseEventStatus.ADVERSE,
                    reason=f"CRITICAL: {symptom} detected. Immediate medical evaluation required.",
                    recommended_action=RecommendedAction.ADMIT_TO_HOSPITAL,
                    confidence_score=0.98
                )
        
        # Check vital signs for critical values
        if patient.vitals:
            # Check oxygen saturation
            if (patient.vitals.oxygen_saturation and 
                patient.vitals.oxygen_saturation < self.vital_thresholds["oxygen_saturation_low"]):
                return PatientResult(
                    patient_id=patient.patient_id,
                    adverse_event=AdverseEventStatus.ADVERSE,
                    reason=f"CRITICAL: Low oxygen saturation ({patient.vitals.oxygen_saturation}%). Immediate evaluation required.",
                    recommended_action=RecommendedAction.ADMIT_TO_HOSPITAL,
                    confidence_score=0.98
                )
            
            # Check blood pressure
            if patient.vitals.blood_pressure:
                try:
                    systolic, diastolic = map(
                        int, patient.vitals.blood_pressure.split("/")
                    )
                    if systolic < self.vital_thresholds["systolic_low"]:
                        return PatientResult(
                            patient_id=patient.patient_id,
                            adverse_event=AdverseEventStatus.ADVERSE,
                            reason=f"CRITICAL: Hypotension detected (BP: {patient.vitals.blood_pressure}). Immediate evaluation required.",
                            recommended_action=RecommendedAction.ADMIT_TO_HOSPITAL,
                            confidence_score=0.97
                        )
                    if (systolic >= self.vital_thresholds["systolic_high"] or 
                        diastolic >= self.vital_thresholds["diastolic_high"]):
                        return PatientResult(
                            patient_id=patient.patient_id,
                            adverse_event=AdverseEventStatus.ADVERSE,
                            reason=f"CRITICAL: Severe hypertension detected (BP: {patient.vitals.blood_pressure}). Urgent evaluation required.",
                            recommended_action=RecommendedAction.ADMIT_TO_HOSPITAL,
                            confidence_score=0.96
                        )
                except (ValueError, AttributeError):
                    pass  # Invalid BP format, continue to LLM analysis
        
        return None
    
    def _validate_result(
        self,
        patient: PatientRecord,
        result: PatientResult
    ) -> PatientResult:
        """
        Validate and potentially adjust LLM result.
        
        Ensures clinical rules are followed and adjusts recommendations
        based on vital signs and symptom patterns.
        
        Args:
            patient: Original patient record
            result: LLM analysis result
            
        Returns:
            Validated patient result
        """
        # Rule 1: NOT_ADVERSE must have MONITOR_ONLY action
        if (result.adverse_event == AdverseEventStatus.NOT_ADVERSE and
            result.recommended_action != RecommendedAction.MONITOR_ONLY):
            return PatientResult(
                patient_id=result.patient_id,
                adverse_event=result.adverse_event,
                reason=result.reason,
                recommended_action=RecommendedAction.MONITOR_ONLY,
                confidence_score=result.confidence_score
            )
        
        # Rule 2: Escalate if vitals are concerning but marked NOT_ADVERSE
        if patient.vitals and result.adverse_event == AdverseEventStatus.NOT_ADVERSE:
            should_escalate = False
            escalation_reason = ""
            
            if (patient.vitals.temperature and 
                patient.vitals.temperature >= self.vital_thresholds["temperature_fever"]):
                should_escalate = True
                escalation_reason = f"fever ({patient.vitals.temperature}°F)"
            
            if (patient.vitals.heart_rate and 
                patient.vitals.heart_rate >= self.vital_thresholds["heart_rate_tachycardia"]):
                should_escalate = True
                escalation_reason = f"tachycardia ({patient.vitals.heart_rate} bpm)"
            
            if should_escalate:
                return PatientResult(
                    patient_id=result.patient_id,
                    adverse_event=AdverseEventStatus.ADVERSE,
                    reason=f"Escalated due to {escalation_reason}. {result.reason}",
                    recommended_action=RecommendedAction.TELEHEALTH_FOLLOW_UP,
                    confidence_score=min(0.85, result.confidence_score)
                )
        
        # Rule 3: Ensure confidence score is bounded
        confidence = max(0.0, min(1.0, result.confidence_score))
        if confidence != result.confidence_score:
            return PatientResult(
                patient_id=result.patient_id,
                adverse_event=result.adverse_event,
                reason=result.reason,
                recommended_action=result.recommended_action,
                confidence_score=confidence
            )
        
        return result
    
    def _log_decision(
        self,
        batch_id: str,
        patient_id: str,
        result: PatientResult,
        start_time: datetime,
        analysis_type: str
    ) -> None:
        """Log the clinical decision to audit log."""
        processing_time = (
            datetime.now(timezone.utc) - start_time
        ).total_seconds() * 1000
        
        audit_logger.log_patient_decision(
            batch_id=batch_id,
            patient_id=patient_id,
            decision=result.adverse_event,
            action=result.recommended_action,
            confidence=result.confidence_score,
            reason=result.reason,
            processing_time_ms=processing_time
        )
    
    async def analyze_batch(
        self,
        patients: list[PatientRecord],
        batch_id: str,
        parallel: bool = True
    ) -> list[PatientResult]:
        """
        Analyze a batch of patients.
        
        Args:
            patients: List of patient records
            batch_id: Batch identifier
            parallel: Whether to process patients in parallel
            
        Returns:
            List of patient results
        """
        if parallel:
            tasks = [
                self.analyze_patient(patient, batch_id)
                for patient in patients
            ]
            return await asyncio.gather(*tasks)
        else:
            results = []
            for patient in patients:
                result = await self.analyze_patient(patient, batch_id)
                results.append(result)
            return results


# Global decision engine instance
decision_engine = ClinicalDecisionEngine()
