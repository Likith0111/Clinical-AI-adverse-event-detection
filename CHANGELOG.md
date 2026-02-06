# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added
- Placeholder for upcoming changes

---

## [1.0.0] - 2026-02-05

### Added
- Initial release of Adverse Event AI
- FastAPI-based REST API for clinical decision support
- Batch processing for up to 10 patient records per request
- LLM integration with OpenAI, Anthropic, and mock providers
- Clinical decision engine with safety screening
- Pydantic-based request/response validation
- Comprehensive audit logging system
- Role-based access control framework
- Terraform configurations for AWS EC2 deployment
- Interactive API documentation (Swagger/ReDoc)
- Unit and integration test suite
- Sample input/output data files
- Clinical prompt template for LLM analysis

### API Endpoints
- `GET /` - API information
- `GET /health` - Health check
- `GET /api/v1/health` - Detailed health status
- `GET /api/v1/info` - API configuration
- `POST /api/v1/analyze` - Batch patient analysis
- `POST /api/v1/analyze/single` - Single patient analysis

### Supported Actions
- ADMIT_TO_HOSPITAL
- OFFICE_VISIT_REQUIRED
- TELEHEALTH_FOLLOW_UP
- ADDITIONAL_MEDICATION_NEEDED
- MONITOR_ONLY

### Infrastructure
- VPC with public subnets
- EC2 instance configuration
- IAM roles and policies
- S3 bucket for audit logs
- CloudWatch log group
- Security group configuration

---

## Version History

| Version | Date | Description |
|---------|------|-------------|
| 1.0.0 | 2026-02-05 | Initial release |
