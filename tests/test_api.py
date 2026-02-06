"""
API endpoint tests using FastAPI TestClient.
"""

import pytest
from fastapi.testclient import TestClient
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import app


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


class TestHealthEndpoints:
    """Tests for health and info endpoints."""
    
    def test_root_endpoint(self, client):
        """Test root endpoint returns API info."""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data
        assert "disclaimer" in data
    
    def test_health_endpoint(self, client):
        """Test health endpoint returns healthy status."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_api_health_endpoint(self, client):
        """Test API v1 health endpoint."""
        response = client.get("/api/v1/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "llm_status" in data
    
    def test_api_info_endpoint(self, client):
        """Test API info endpoint."""
        response = client.get("/api/v1/info")
        
        assert response.status_code == 200
        data = response.json()
        assert data["max_batch_size"] == 10
        assert "supported_actions" in data


class TestAnalyzeEndpoint:
    """Tests for the analyze endpoint."""
    
    def test_analyze_valid_batch(self, client):
        """Test analyzing a valid batch."""
        payload = {
            "batch_id": "test_001",
            "patients": [
                {
                    "patient_id": "P001",
                    "procedure": "Test Procedure",
                    "procedure_date": "2026-02-01",
                    "symptoms_reported": ["mild pain"],
                    "symptom_onset": "24 hours post-procedure",
                    "vitals": {
                        "temperature": 98.6,
                        "heart_rate": 72,
                        "blood_pressure": "120/80"
                    }
                }
            ]
        }
        
        response = client.post("/api/v1/analyze", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["batch_id"] == "test_001"
        assert len(data["results"]) == 1
        assert data["results"][0]["patient_id"] == "P001"
    
    def test_analyze_adverse_patient(self, client):
        """Test analyzing a patient with adverse symptoms."""
        payload = {
            "batch_id": "test_002",
            "patients": [
                {
                    "patient_id": "P002",
                    "procedure": "Appendectomy",
                    "procedure_date": "2026-02-01",
                    "symptoms_reported": ["severe pain", "fever", "vomiting"],
                    "symptom_onset": "12 hours post-procedure",
                    "vitals": {
                        "temperature": 102.5,
                        "heart_rate": 115,
                        "blood_pressure": "118/74"
                    }
                }
            ]
        }
        
        response = client.post("/api/v1/analyze", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        result = data["results"][0]
        assert result["adverse_event"] == "ADVERSE"
        assert result["confidence_score"] > 0.5
    
    def test_analyze_batch_too_large(self, client):
        """Test that oversized batch is rejected."""
        patients = [
            {
                "patient_id": f"P{i:03d}",
                "procedure": "Test",
                "procedure_date": "2026-02-01",
                "symptoms_reported": ["pain"],
                "symptom_onset": "24 hours"
            }
            for i in range(11)
        ]
        
        payload = {
            "batch_id": "test_large",
            "patients": patients
        }
        
        response = client.post("/api/v1/analyze", json=payload)
        
        assert response.status_code == 422  # Validation error
    
    def test_analyze_missing_required_fields(self, client):
        """Test that missing required fields are rejected."""
        payload = {
            "batch_id": "test_missing",
            "patients": [
                {
                    "patient_id": "P001"
                    # Missing required fields
                }
            ]
        }
        
        response = client.post("/api/v1/analyze", json=payload)
        
        assert response.status_code == 422
    
    def test_analyze_invalid_date_format(self, client):
        """Test that invalid date format is rejected."""
        payload = {
            "batch_id": "test_date",
            "patients": [
                {
                    "patient_id": "P001",
                    "procedure": "Test",
                    "procedure_date": "02-01-2026",  # Wrong format
                    "symptoms_reported": ["pain"],
                    "symptom_onset": "24 hours"
                }
            ]
        }
        
        response = client.post("/api/v1/analyze", json=payload)
        
        assert response.status_code == 422


class TestAuthentication:
    """Tests for authentication (demo mode)."""
    
    def test_analyze_with_valid_token(self, client):
        """Test analyze with valid demo token."""
        payload = {
            "batch_id": "test_auth",
            "patients": [
                {
                    "patient_id": "P001",
                    "procedure": "Test",
                    "procedure_date": "2026-02-01",
                    "symptoms_reported": ["pain"],
                    "symptom_onset": "24 hours"
                }
            ]
        }
        
        response = client.post(
            "/api/v1/analyze",
            json=payload,
            headers={"Authorization": "Bearer demo-token-clinician"}
        )
        
        assert response.status_code == 200
    
    def test_analyze_with_invalid_token(self, client):
        """Test analyze with invalid token returns 401."""
        payload = {
            "batch_id": "test_auth",
            "patients": [
                {
                    "patient_id": "P001",
                    "procedure": "Test",
                    "procedure_date": "2026-02-01",
                    "symptoms_reported": ["pain"],
                    "symptom_onset": "24 hours"
                }
            ]
        }
        
        response = client.post(
            "/api/v1/analyze",
            json=payload,
            headers={"Authorization": "Bearer invalid-token"}
        )
        
        assert response.status_code == 401


class TestSinglePatientEndpoint:
    """Tests for single patient endpoint."""
    
    def test_single_patient_valid(self, client):
        """Test single patient endpoint with one patient."""
        payload = {
            "batch_id": "single_001",
            "patients": [
                {
                    "patient_id": "P001",
                    "procedure": "Test",
                    "procedure_date": "2026-02-01",
                    "symptoms_reported": ["mild pain"],
                    "symptom_onset": "24 hours"
                }
            ]
        }
        
        response = client.post("/api/v1/analyze/single", json=payload)
        
        assert response.status_code == 200
        assert len(response.json()["results"]) == 1
    
    def test_single_patient_rejects_multiple(self, client):
        """Test single patient endpoint rejects multiple patients."""
        payload = {
            "batch_id": "single_002",
            "patients": [
                {
                    "patient_id": "P001",
                    "procedure": "Test",
                    "procedure_date": "2026-02-01",
                    "symptoms_reported": ["pain"],
                    "symptom_onset": "24 hours"
                },
                {
                    "patient_id": "P002",
                    "procedure": "Test",
                    "procedure_date": "2026-02-01",
                    "symptoms_reported": ["pain"],
                    "symptom_onset": "24 hours"
                }
            ]
        }
        
        response = client.post("/api/v1/analyze/single", json=payload)
        
        assert response.status_code == 400


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
