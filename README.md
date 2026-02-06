# Adverse Event AI

**A production-grade clinical decision support system for post-procedure adverse event detection**

Built with FastAPI, Python, and LLM integration for intelligent clinical reasoning.

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Installation](#installation)
- [Usage](#usage)
- [API Reference](#api-reference)
- [Configuration](#configuration)
- [Testing](#testing)
- [Deployment](#deployment)
- [Project Structure](#project-structure)
- [Contributing](#contributing)
- [License](#license)
- [Disclaimer](#disclaimer)

---

## Overview

Adverse Event AI is an intelligent clinical decision support system designed to analyze patient-reported post-procedure symptoms and identify potential adverse events. The system uses a combination of rule-based clinical logic and Large Language Model (LLM) powered reasoning to provide:

- Adverse event classification (ADVERSE / NOT_ADVERSE)
- Clinical reasoning explanations
- Recommended actions for healthcare providers
- Confidence scoring for each assessment

This project demonstrates proficiency in:
- RESTful API design with FastAPI
- Healthcare domain modeling
- LLM integration patterns
- Production-ready Python architecture
- Infrastructure as Code (Terraform)
- Comprehensive testing strategies

---

## Features

| Feature | Description |
|---------|-------------|
| Batch Processing | Analyze up to 10 patient records per API call |
| LLM Integration | Supports OpenAI, Anthropic Claude, or mock mode |
| Clinical Safety Screening | Rule-based pre-screening for critical conditions |
| Structured Output | Consistent JSON responses with standardized fields |
| Audit Logging | Comprehensive logging for compliance and traceability |
| Role-Based Access Control | Extensible authentication and authorization framework |
| Input Validation | Pydantic-based request/response validation |
| AWS Deployment Ready | Terraform configurations for EC2 deployment |

---

## Architecture

```
                                 +------------------+
                                 |   Client/User    |
                                 +--------+---------+
                                          |
                                          v
+-------------------------------------------------------------------------+
|                            FastAPI Application                           |
+-------------------------------------------------------------------------+
|                                                                         |
|  +-------------+    +-------------+    +-----------------------------+  |
|  |  API Layer  |    |    Auth     |    |       Audit Logger          |  |
|  |  (api.py)   |    |  (auth.py)  |    |    (audit_logger.py)        |  |
|  +------+------+    +------+------+    +--------------+--------------+  |
|         |                  |                         |                  |
|         v                  v                         v                  |
|  +------+------------------+-------------------------+--------------+   |
|  |                    Batch Processor                               |   |
|  |                 (batch_processor.py)                             |   |
|  +----------------------------------+-------------------------------+   |
|                                     |                                   |
|                                     v                                   |
|  +----------------------------------+-------------------------------+   |
|  |              Clinical Decision Engine                            |   |
|  |               (decision_engine.py)                               |   |
|  |  - Safety screening for critical conditions                      |   |
|  |  - Result validation and adjustment                              |   |
|  +----------------------------------+-------------------------------+   |
|                                     |                                   |
|                                     v                                   |
|  +----------------------------------+-------------------------------+   |
|  |                     LLM Engine                                   |   |
|  |                  (llm_engine.py)                                 |   |
|  |  +------------+  +-------------+  +--------------+               |   |
|  |  |  OpenAI    |  |  Anthropic  |  | Mock Provider|               |   |
|  |  |  Provider  |  |   Provider  |  |  (Testing)   |               |   |
|  |  +------------+  +-------------+  +--------------+               |   |
|  +------------------------------------------------------------------+   |
|                                                                         |
+-------------------------------------------------------------------------+
```

### Component Responsibilities

| Component | Responsibility |
|-----------|----------------|
| `main.py` | Application initialization, middleware, exception handlers |
| `api.py` | HTTP endpoint definitions and request handling |
| `schemas.py` | Pydantic models for request/response validation |
| `batch_processor.py` | Batch validation)and processing orchestration |
| `decision_engine.py` | Clinical decision logic and safety screening |
| `llm_engine.py` | LLM provider abstraction and prompt management |
| `audit_logger.py` | Structured audit logging for compliance |
| `auth.py` | Authentication and role-based access control |

---

## Installation

### Prerequisites

- Python 3.10 or higher
- pip package manager
- Git

### Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/adverse-event-ai.git
cd adverse-event-ai

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
.\venv\Scripts\Activate.ps1
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment configuration
cp .env.example .env
```

### Running the Application

```bash
# Development mode with auto-reload
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Production mode
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Access the application:
- API Root: http://localhost:8000
- Interactive Documentation: http://localhost:8000/docs
- ReDoc Documentation: http://localhost:8000/redoc

---

## Usage

### Basic Example

```python
import requests

url = "http://localhost:8000/api/v1/analyze"
headers = {
    "Content-Type": "application/json",
    "Authorization": "Bearer demo-token-clinician"
}

payload = {
    "batch_id": "batch_001",
    "patients": [
        {
            "patient_id": "P001",
            "procedure": "Laparoscopic cholecystectomy",
            "procedure_date": "2026-02-01",
            "symptoms_reported": ["fever", "abdominal pain", "nausea"],
            "symptom_onset": "24 hours post-procedure",
            "vitals": {
                "temperature": 101.8,
                "heart_rate": 102,
                "blood_pressure": "130/85"
            }
        }
    ]
}

response = requests.post(url, json=payload, headers=headers)
print(response.json())
```

### cURL Example

```bash
curl -X POST "http://localhost:8000/api/v1/analyze" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer demo-token-clinician" \
  -d '{
    "batch_id": "batch_001",
    "patients": [{
      "patient_id": "P001",
      "procedure": "Appendectomy",
      "procedure_date": "2026-02-01",
      "symptoms_reported": ["severe pain", "fever"],
      "symptom_onset": "12 hours post-procedure",
      "vitals": {"temperature": 102.4, "heart_rate": 115}
    }]
  }'
```

---

## API Reference

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API information and links |
| GET | `/health` | Health check for load balancers |
| GET | `/api/v1/health` | Detailed health status |
| GET | `/api/v1/info` | API configuration information |
| POST | `/api/v1/analyze` | Analyze patient batch for adverse events |
| POST | `/api/v1/analyze/single` | Analyze single patient record |

### Request Schema

```json
{
  "batch_id": "string (required)",
  "patients": [
    {
      "patient_id": "string (required)",
      "procedure": "string (required)",
      "procedure_date": "string (required, YYYY-MM-DD)",
      "symptoms_reported": ["array of strings (required)"],
      "symptom_onset": "string (required)",
      "vitals": {
        "temperature": "number (optional)",
        "heart_rate": "integer (optional)",
        "blood_pressure": "string (optional)",
        "respiratory_rate": "integer (optional)",
        "oxygen_saturation": "number (optional)"
      }
    }
  ]
}
```

### Response Schema

```json
{
  "batch_id": "string",
  "results": [
    {
      "patient_id": "string",
      "adverse_event": "ADVERSE | NOT_ADVERSE",
      "reason": "string (clinical explanation)",
      "recommended_action": "ADMIT_TO_HOSPITAL | OFFICE_VISIT_REQUIRED | TELEHEALTH_FOLLOW_UP | ADDITIONAL_MEDICATION_NEEDED | MONITOR_ONLY",
      "confidence_score": "number (0.0 - 1.0)"
    }
  ]
}
```

### Recommended Actions

| Action | Description | Severity |
|--------|-------------|----------|
| ADMIT_TO_HOSPITAL | Immediate hospitalization required | Critical |
| OFFICE_VISIT_REQUIRED | In-person clinical evaluation needed | High |
| TELEHEALTH_FOLLOW_UP | Remote consultation recommended | Moderate |
| ADDITIONAL_MEDICATION_NEEDED | Prescription adjustment required | Moderate |
| MONITOR_ONLY | Continue routine monitoring | Low |

---

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `ENVIRONMENT` | Deployment environment | `development` |
| `HOST` | Server bind address | `0.0.0.0` |
| `PORT` | Server port | `8000` |
| `LOG_LEVEL` | Logging verbosity | `INFO` |
| `OPENAI_API_KEY` | OpenAI API key | None |
| `OPENAI_MODEL` | OpenAI model name | `gpt-4` |
| `ANTHROPIC_API_KEY` | Anthropic API key | None |
| `ANTHROPIC_MODEL` | Anthropic model name | `claude-3-sonnet-20240229` |
| `AUDIT_LOG_DIR` | Audit log directory | `logs/audit` |
| `CORS_ORIGINS` | Allowed CORS origins | `*` |

### LLM Provider Selection

The system automatically selects an LLM provider based on available API keys:

1. OpenAI (if `OPENAI_API_KEY` is configured)
2. Anthropic (if `ANTHROPIC_API_KEY` is configured)
3. Mock Provider (fallback for testing and demonstration)

---

## Testing

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run with coverage report
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_batch_processing.py -v

# Run specific test class
pytest tests/test_api.py::TestAnalyzeEndpoint -v
```

### Test Coverage

The test suite includes:
- Unit tests for batch processing logic
- API endpoint integration tests
- Schema validation tests
- Edge case handling tests

---

## Deployment

### Local Development

```bash
python -m uvicorn app.main:app --reload
```

### Production with Gunicorn

```bash
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
```

### AWS EC2 Deployment

The `terraform/` directory contains Infrastructure as Code for AWS deployment:

```bash
cd terraform

# Initialize Terraform
terraform init

# Review deployment plan
terraform plan -var="key_pair_name=your-key"

# Deploy infrastructure
terraform apply -var="key_pair_name=your-key"
```

Resources provisioned:
- VPC with public subnets
- EC2 instance (t3.micro, free-tier eligible)
- Security groups
- IAM roles and policies
- S3 bucket for audit logs
- CloudWatch log group

---

## Project Structure

```
adverse-event-ai/
├── app/
│   ├── __init__.py           # Package initialization
│   ├── main.py               # FastAPI application entry point
│   ├── api.py                # API endpoint handlers
│   ├── schemas.py            # Pydantic data models
│   ├── batch_processor.py    # Batch processing logic
│   ├── llm_engine.py         # LLM provider abstraction
│   ├── decision_engine.py    # Clinical decision logic
│   ├── audit_logger.py       # Audit logging system
│   └── auth.py               # Authentication framework
├── prompts/
│   └── adverse_event_prompt.txt
├── data/
│   ├── sample_input.json
│   └── sample_output.json
├── terraform/
│   ├── main.tf
│   ├── variables.tf
│   └── outputs.tf
├── tests/
│   ├── __init__.py
│   ├── test_batch_processing.py
│   └── test_api.py
├── .env.example
├── .gitignore
├── requirements.txt
├── LICENSE
├── CHANGELOG.md
├── CONTRIBUTING.md
└── README.md
```

---

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

## Disclaimer

**IMPORTANT**: This system is designed for clinical decision **support** only. It is NOT a diagnostic tool and should NOT be used as the sole basis for clinical decisions.

- All recommendations must be reviewed by qualified healthcare professionals
- The system is intended to assist, not replace, clinical judgment
- This is a demonstration project and should not be used in production healthcare settings without proper validation, certification, and regulatory approval

---

## Author

Built as a demonstration of production-grade Python API development, healthcare domain modeling, and LLM integration patterns.
