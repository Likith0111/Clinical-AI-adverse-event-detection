"""
LLM Engine module for clinical reasoning.

This module handles interaction with Large Language Models for
analyzing patient symptoms and generating clinical assessments.

Supports multiple LLM providers with a mockable interface for testing.
"""

import json
import os
import re
from abc import ABC, abstractmethod
from typing import Optional
import logging

from app.schemas import (
    PatientRecord,
    PatientResult,
    AdverseEventStatus,
    RecommendedAction
)

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""
    
    @abstractmethod
    async def generate(self, prompt: str) -> str:
        """
        Generate a response from the LLM.
        
        Args:
            prompt: Input prompt for the LLM
            
        Returns:
            Generated response text
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the LLM provider is available."""
        pass


class MockLLMProvider(LLMProvider):
    """
    Mock LLM provider for testing and demo purposes.
    
    Implements rule-based clinical logic to simulate LLM responses
    without requiring actual API calls.
    """
    
    def __init__(self):
        self.name = "MockLLM"
    
    async def generate(self, prompt: str) -> str:
        """Generate mock response based on symptoms in prompt."""
        # This is handled by the decision engine for mock mode
        return "MOCK_RESPONSE"
    
    def is_available(self) -> bool:
        """Mock provider is always available."""
        return True


class OpenAIProvider(LLMProvider):
    """
    OpenAI LLM provider.
    
    Requires OPENAI_API_KEY environment variable.
    """
    
    def __init__(self):
        self.api_key = os.environ.get("OPENAI_API_KEY")
        self.model = os.environ.get("OPENAI_MODEL", "gpt-4")
        self.name = "OpenAI"
    
    async def generate(self, prompt: str) -> str:
        """Generate response using OpenAI API."""
        if not self.is_available():
            raise RuntimeError("OpenAI API key not configured")
        
        try:
            import openai
            client = openai.AsyncOpenAI(api_key=self.api_key)
            
            response = await client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a clinical decision support AI. "
                                   "Respond only with valid JSON."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=1000
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise
    
    def is_available(self) -> bool:
        """Check if OpenAI API key is configured."""
        return self.api_key is not None and len(self.api_key) > 0


class AnthropicProvider(LLMProvider):
    """
    Anthropic Claude LLM provider.
    
    Requires ANTHROPIC_API_KEY environment variable.
    """
    
    def __init__(self):
        self.api_key = os.environ.get("ANTHROPIC_API_KEY")
        self.model = os.environ.get("ANTHROPIC_MODEL", "claude-3-sonnet-20240229")
        self.name = "Anthropic"
    
    async def generate(self, prompt: str) -> str:
        """Generate response using Anthropic API."""
        if not self.is_available():
            raise RuntimeError("Anthropic API key not configured")
        
        try:
            import anthropic
            client = anthropic.AsyncAnthropic(api_key=self.api_key)
            
            response = await client.messages.create(
                model=self.model,
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return response.content[0].text
            
        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            raise
    
    def is_available(self) -> bool:
        """Check if Anthropic API key is configured."""
        return self.api_key is not None and len(self.api_key) > 0


class LLMEngine:
    """
    Main LLM engine for clinical analysis.
    
    Manages LLM provider selection and prompt construction
    for patient symptom analysis.
    """
    
    def __init__(self, provider: Optional[LLMProvider] = None):
        """
        Initialize LLM engine.
        
        Args:
            provider: LLM provider to use. If None, selects automatically.
        """
        self.provider = provider or self._select_provider()
        self.prompt_template = self._load_prompt_template()
    
    def _select_provider(self) -> LLMProvider:
        """
        Select the best available LLM provider.
        
        Returns:
            Selected LLM provider
        """
        # Try providers in order of preference
        providers = [
            OpenAIProvider(),
            AnthropicProvider(),
            MockLLMProvider(),
        ]
        
        for provider in providers:
            if provider.is_available():
                logger.info(f"Selected LLM provider: {provider.name}")
                return provider
        
        # Fallback to mock provider
        logger.warning("No LLM API configured, using mock provider")
        return MockLLMProvider()
    
    def _load_prompt_template(self) -> str:
        """
        Load the prompt template from file.
        
        Returns:
            Prompt template string
        """
        prompt_path = os.environ.get(
            "PROMPT_TEMPLATE_PATH",
            "prompts/adverse_event_prompt.txt"
        )
        
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            logger.warning(f"Prompt template not found at {prompt_path}, using default")
            return self._get_default_prompt_template()
    
    def _get_default_prompt_template(self) -> str:
        """Get the default prompt template."""
        return """You are a clinical AI decision-support system analyzing post-procedure symptoms.

PATIENT DATA:
{patient_data}

TASK:
1. Analyze the symptoms and clinical indicators
2. Determine if this represents an ADVERSE event
3. Provide clinical reasoning
4. Recommend an action
5. Assign a confidence score (0-1)

HIGH-RISK INDICATORS:
- Fever (>100.4°F)
- Severe pain
- Significant swelling
- Bleeding
- Shortness of breath
- Neurological symptoms
- Signs of infection (redness, pus, warmth)
- Abnormal vital signs

RESPOND WITH VALID JSON ONLY:
{{
    "adverse_event": "ADVERSE" or "NOT_ADVERSE",
    "reason": "<concise clinical explanation>",
    "recommended_action": "ADMIT_TO_HOSPITAL" | "OFFICE_VISIT_REQUIRED" | "TELEHEALTH_FOLLOW_UP" | "ADDITIONAL_MEDICATION_NEEDED" | "MONITOR_ONLY",
    "confidence_score": <float between 0 and 1>
}}

If NOT_ADVERSE, recommended_action must be "MONITOR_ONLY".
Be conservative - prioritize patient safety."""
    
    def build_prompt(self, patient: PatientRecord) -> str:
        """
        Build the analysis prompt for a patient.
        
        Args:
            patient: Patient record to analyze
            
        Returns:
            Formatted prompt string
        """
        patient_data = {
            "patient_id": patient.patient_id,
            "procedure": patient.procedure,
            "procedure_date": patient.procedure_date,
            "symptoms": patient.symptoms_reported,
            "symptom_onset": patient.symptom_onset,
            "vitals": patient.vitals.model_dump() if patient.vitals else None,
            "medical_history": patient.medical_history,
            "medications": patient.medications,
            "notes": patient.notes
        }
        
        return self.prompt_template.format(
            patient_data=json.dumps(patient_data, indent=2)
        )
    
    async def analyze_patient(self, patient: PatientRecord) -> PatientResult:
        """
        Analyze a patient record for adverse events.
        
        Args:
            patient: Patient record to analyze
            
        Returns:
            Analysis result
        """
        if isinstance(self.provider, MockLLMProvider):
            # Use rule-based analysis for mock mode
            return self._mock_analyze(patient)
        
        prompt = self.build_prompt(patient)
        
        try:
            response = await self.provider.generate(prompt)
            return self._parse_response(patient.patient_id, response)
        except Exception as e:
            logger.error(f"LLM analysis failed for {patient.patient_id}: {e}")
            # Fallback to conservative assessment
            return PatientResult(
                patient_id=patient.patient_id,
                adverse_event=AdverseEventStatus.ADVERSE,
                reason=f"Analysis error - defaulting to conservative assessment: {str(e)}",
                recommended_action=RecommendedAction.OFFICE_VISIT_REQUIRED,
                confidence_score=0.5
            )
    
    def _parse_response(self, patient_id: str, response: str) -> PatientResult:
        """
        Parse LLM response into PatientResult.
        
        Args:
            patient_id: Patient identifier
            response: Raw LLM response
            
        Returns:
            Parsed patient result
        """
        try:
            # Extract JSON from response (handle markdown code blocks)
            json_match = re.search(r'\{[^{}]*\}', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = json.loads(response)
            
            adverse_status = AdverseEventStatus(data["adverse_event"])
            action = RecommendedAction(data["recommended_action"])
            
            # Enforce rule: NOT_ADVERSE must have MONITOR_ONLY action
            if adverse_status == AdverseEventStatus.NOT_ADVERSE:
                action = RecommendedAction.MONITOR_ONLY
            
            return PatientResult(
                patient_id=patient_id,
                adverse_event=adverse_status,
                reason=data["reason"],
                recommended_action=action,
                confidence_score=float(data["confidence_score"])
            )
            
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.error(f"Failed to parse LLM response: {e}")
            # Conservative fallback
            return PatientResult(
                patient_id=patient_id,
                adverse_event=AdverseEventStatus.ADVERSE,
                reason="Response parsing error - conservative assessment applied",
                recommended_action=RecommendedAction.OFFICE_VISIT_REQUIRED,
                confidence_score=0.5
            )
    
    def _mock_analyze(self, patient: PatientRecord) -> PatientResult:
        """
        Rule-based mock analysis for testing.
        
        Args:
            patient: Patient record to analyze
            
        Returns:
            Analysis result based on symptom rules
        """
        symptoms_lower = [s.lower() for s in patient.symptoms_reported]
        
        # High-risk symptom patterns
        high_risk_symptoms = {
            "shortness of breath", "chest pain", "severe pain",
            "heavy bleeding", "loss of consciousness", "seizure",
            "severe headache", "vision loss", "paralysis",
            "leg weakness", "numbness", "loss of balance"
        }
        
        moderate_risk_symptoms = {
            "fever", "vomiting", "dizziness", "pus", "discharge",
            "redness", "infection", "swelling", "bleeding",
            "blurred vision"
        }
        
        low_risk_symptoms = {
            "mild pain", "mild swelling", "discomfort", "bloating",
            "minor", "localized pain", "irritation"
        }
        
        # Check for high-risk symptoms
        has_high_risk = any(
            any(hr in symptom for hr in high_risk_symptoms)
            for symptom in symptoms_lower
        )
        
        has_moderate_risk = any(
            any(mr in symptom for mr in moderate_risk_symptoms)
            for symptom in symptoms_lower
        )
        
        has_only_low_risk = all(
            any(lr in symptom for lr in low_risk_symptoms)
            for symptom in symptoms_lower
        ) if symptoms_lower else True
        
        # Check vitals
        vitals_concerning = False
        vitals_critical = False
        
        if patient.vitals:
            if patient.vitals.temperature and patient.vitals.temperature >= 102.0:
                vitals_critical = True
            elif patient.vitals.temperature and patient.vitals.temperature >= 100.4:
                vitals_concerning = True
            
            if patient.vitals.heart_rate and patient.vitals.heart_rate >= 110:
                vitals_critical = True
            elif patient.vitals.heart_rate and patient.vitals.heart_rate >= 100:
                vitals_concerning = True
        
        # Decision logic
        if has_high_risk or vitals_critical:
            return PatientResult(
                patient_id=patient.patient_id,
                adverse_event=AdverseEventStatus.ADVERSE,
                reason=self._generate_reason(patient, "high-risk"),
                recommended_action=RecommendedAction.ADMIT_TO_HOSPITAL,
                confidence_score=0.92
            )
        elif has_moderate_risk or vitals_concerning:
            # Determine action based on severity
            if vitals_concerning and has_moderate_risk:
                action = RecommendedAction.OFFICE_VISIT_REQUIRED
                confidence = 0.88
            elif "pus" in str(symptoms_lower) or "discharge" in str(symptoms_lower):
                action = RecommendedAction.OFFICE_VISIT_REQUIRED
                confidence = 0.90
            elif "blurred vision" in str(symptoms_lower):
                action = RecommendedAction.TELEHEALTH_FOLLOW_UP
                confidence = 0.70
            else:
                action = RecommendedAction.TELEHEALTH_FOLLOW_UP
                confidence = 0.78
            
            return PatientResult(
                patient_id=patient.patient_id,
                adverse_event=AdverseEventStatus.ADVERSE,
                reason=self._generate_reason(patient, "moderate-risk"),
                recommended_action=action,
                confidence_score=confidence
            )
        elif has_only_low_risk:
            return PatientResult(
                patient_id=patient.patient_id,
                adverse_event=AdverseEventStatus.NOT_ADVERSE,
                reason=self._generate_reason(patient, "low-risk"),
                recommended_action=RecommendedAction.MONITOR_ONLY,
                confidence_score=0.90
            )
        else:
            # Default conservative approach for unclear cases
            return PatientResult(
                patient_id=patient.patient_id,
                adverse_event=AdverseEventStatus.ADVERSE,
                reason=self._generate_reason(patient, "unclear"),
                recommended_action=RecommendedAction.TELEHEALTH_FOLLOW_UP,
                confidence_score=0.65
            )
    
    def _generate_reason(self, patient: PatientRecord, risk_level: str) -> str:
        """Generate clinical reasoning based on risk level."""
        symptoms_str = ", ".join(patient.symptoms_reported)
        
        vitals_info = ""
        if patient.vitals:
            if patient.vitals.temperature:
                vitals_info += f" Temperature: {patient.vitals.temperature}°F."
            if patient.vitals.heart_rate:
                vitals_info += f" Heart rate: {patient.vitals.heart_rate} bpm."
        
        if risk_level == "high-risk":
            return (
                f"High-risk symptoms detected ({symptoms_str}) "
                f"{patient.symptom_onset} following {patient.procedure}."
                f"{vitals_info} Immediate clinical evaluation required."
            )
        elif risk_level == "moderate-risk":
            return (
                f"Concerning symptoms ({symptoms_str}) reported "
                f"{patient.symptom_onset} after {patient.procedure}."
                f"{vitals_info} Clinical follow-up recommended."
            )
        elif risk_level == "low-risk":
            return (
                f"Symptoms reported ({symptoms_str}) are consistent with "
                f"expected post-procedure recovery from {patient.procedure}. "
                f"Vital signs within normal limits."
            )
        else:
            return (
                f"Symptoms ({symptoms_str}) require evaluation to "
                f"determine clinical significance following {patient.procedure}."
            )
    
    def get_provider_status(self) -> dict:
        """Get the current provider status."""
        return {
            "provider": self.provider.name,
            "available": self.provider.is_available(),
            "mode": "mock" if isinstance(self.provider, MockLLMProvider) else "live"
        }


# Global LLM engine instance
llm_engine = LLMEngine()
