# Contributing to Adverse Event AI

Thank you for your interest in contributing to this project. This document provides guidelines and instructions for contributing.

---

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Making Changes](#making-changes)
- [Code Style](#code-style)
- [Testing](#testing)
- [Submitting Changes](#submitting-changes)
- [Reporting Issues](#reporting-issues)

---

## Code of Conduct

This project adheres to a code of conduct that all contributors are expected to follow:

- Be respectful and inclusive
- Provide constructive feedback
- Focus on the best outcome for the project
- Accept responsibility for mistakes and learn from them

---

## Getting Started

1. Fork the repository on GitHub
2. Clone your fork locally
3. Set up the development environment
4. Create a branch for your changes
5. Make your changes and test them
6. Submit a pull request

---

## Development Setup

```bash
# Clone your fork
git clone https://github.com/yourusername/adverse-event-ai.git
cd adverse-event-ai

# Add upstream remote
git remote add upstream https://github.com/originalowner/adverse-event-ai.git

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
# or
.\venv\Scripts\Activate.ps1  # Windows

# Install dependencies including dev tools
pip install -r requirements.txt

# Copy environment file
cp .env.example .env
```

---

## Making Changes

### Branch Naming

Use descriptive branch names:

- `feature/add-new-endpoint` - New features
- `fix/batch-validation-error` - Bug fixes
- `docs/update-api-reference` - Documentation updates
- `refactor/llm-engine-cleanup` - Code refactoring
- `test/add-edge-case-tests` - Test additions

### Commit Messages

Write clear, concise commit messages:

```
<type>: <subject>

<body>

<footer>
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

Example:
```
feat: add patient age validation to schemas

Added age field validation to PatientRecord schema with
range checks (0-150) to prevent invalid data entry.

Closes #123
```

---

## Code Style

### Python Style Guide

This project follows PEP 8 with the following specifications:

- Maximum line length: 88 characters (Black default)
- Use type hints for function signatures
- Write docstrings for all public functions and classes
- Use meaningful variable names

### Formatting Tools

```bash
# Format code with Black
black app/ tests/

# Sort imports with isort
isort app/ tests/

# Check for issues with Ruff
ruff check app/ tests/
```

### Type Checking

```bash
# Run mypy for type checking
mypy app/
```

---

## Testing

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_api.py -v
```

### Writing Tests

- Place tests in the `tests/` directory
- Name test files with `test_` prefix
- Name test functions with `test_` prefix
- Use descriptive test names
- Include both positive and negative test cases
- Test edge cases

Example:

```python
class TestBatchValidation:
    """Tests for batch validation logic."""
    
    def test_valid_batch_passes_validation(self):
        """Test that a properly formatted batch passes validation."""
        # Arrange
        request = create_valid_batch_request()
        
        # Act
        is_valid, error = batch_processor.validate_batch(request)
        
        # Assert
        assert is_valid is True
        assert error is None
    
    def test_oversized_batch_fails_validation(self):
        """Test that batch exceeding max size is rejected."""
        # Arrange
        request = create_oversized_batch_request()
        
        # Act
        is_valid, error = batch_processor.validate_batch(request)
        
        # Assert
        assert is_valid is False
        assert "exceeds maximum" in error
```

---

## Submitting Changes

### Pull Request Process

1. Ensure all tests pass locally
2. Update documentation if needed
3. Add entry to CHANGELOG.md under "Unreleased"
4. Push your branch to your fork
5. Create a pull request against the `main` branch
6. Fill out the pull request template
7. Wait for review and address feedback

### Pull Request Checklist

- [ ] Code follows project style guidelines
- [ ] Tests added/updated for changes
- [ ] Documentation updated if needed
- [ ] CHANGELOG.md updated
- [ ] All tests pass
- [ ] No merge conflicts

---

## Reporting Issues

### Bug Reports

When reporting bugs, include:

- Clear, descriptive title
- Steps to reproduce the issue
- Expected behavior
- Actual behavior
- Environment details (OS, Python version)
- Relevant logs or error messages

### Feature Requests

When requesting features, include:

- Clear description of the feature
- Use case and motivation
- Proposed implementation (if any)
- Potential impact on existing functionality

---

## Questions

If you have questions, please:

1. Check existing documentation
2. Search existing issues
3. Open a new issue with the "question" label

Thank you for contributing.
