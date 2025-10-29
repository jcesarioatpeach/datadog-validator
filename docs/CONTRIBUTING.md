# Contributing Guide

**How to extend validators, add formatters, and contribute to Datadog Validator.**

---

## Overview

Datadog Validator follows the **bricks and studs** philosophy: modular components with clear interfaces that can be extended independently.

**Key principles:**
- **Ruthless simplicity** - Keep code minimal and clear
- **Pure code** - No AI, deterministic logic only
- **Validation only** - Never modify files
- **Standard interfaces** - Consistent patterns across modules

---

## Development Setup

### Prerequisites

- Python 3.11 or higher
- `uv` package manager (recommended)
- Git for version control

### Initial Setup

```bash
# Clone repository
git clone https://github.com/your-org/datadog-validator
cd datadog-validator

# Install with development dependencies
make install

# Activate virtual environment
source .venv/bin/activate

# Verify setup
make check  # Run linting and formatting
make test   # Run test suite
```

### Development Workflow

```bash
# Before making changes
git checkout -b feature/my-new-validator

# Make changes
# ... edit code ...

# Run checks
make check  # Lint and format
make test   # Run tests

# Commit changes
git add .
git commit -m "Add new validator for X"

# Push and create PR
git push origin feature/my-new-validator
```

---

## Adding a New Validator

Validators check local configuration files for Datadog instrumentation patterns.

### Step 1: Define the Check

**What should the validator check?**
- Which configuration file(s)?
- What patterns indicate proper configuration?
- What patterns indicate problems?
- What actionable guidance can you provide?

**Example:** Validate that Python services use structured logging for Datadog correlation.

### Step 2: Create Validator Module

**File:** `src/datadog_validator/validators/structured_logging.py`

```python
"""Validator for structured logging configuration."""

from datadog_validator.api_client import FeatureCheckResult
from pathlib import Path


def validate_structured_logging(service_dir: str) -> dict[str, FeatureCheckResult]:
    """
    Validate that Python services use structured logging.

    Args:
        service_dir: Absolute path to service root directory

    Returns:
        Dictionary mapping check names to results
    """
    results = {}

    # Check 1: logging configuration file exists
    logging_config = Path(service_dir) / "logging.yaml"

    if not logging_config.exists():
        results["logging_config"] = FeatureCheckResult(
            enabled=False,
            details="No logging.yaml configuration found",
            error="Create logging.yaml with structured logging format"
        )
        return results

    # Check 2: Structured format configured
    config_content = logging_config.read_text()
    has_json_formatter = "json" in config_content.lower()

    results["structured_format"] = FeatureCheckResult(
        enabled=has_json_formatter,
        details="JSON logging format configured" if has_json_formatter
                else "Structured logging not configured",
        error=None if has_json_formatter
              else "Add JSON formatter to logging.yaml for Datadog correlation"
    )

    # Check 3: DD_LOGS_INJECTION enabled
    dockerfile = Path(service_dir) / "Dockerfile"
    dd_logs_injection = False

    if dockerfile.exists():
        dockerfile_content = dockerfile.read_text()
        dd_logs_injection = "DD_LOGS_INJECTION=true" in dockerfile_content

    results["logs_injection"] = FeatureCheckResult(
        enabled=dd_logs_injection,
        details="DD_LOGS_INJECTION enabled" if dd_logs_injection
                else "DD_LOGS_INJECTION not set",
        error=None if dd_logs_injection
              else "Add ENV DD_LOGS_INJECTION=true to Dockerfile"
    )

    return results
```

**Key patterns:**
- **Function signature:** `def validate_X(service_dir: str) -> dict[str, FeatureCheckResult]`
- **Check for file existence** before reading
- **Return actionable errors** with "Fix:" guidance
- **Multiple checks per validator** (return dict with multiple keys)
- **Pure function** - no side effects, no network calls

### Step 3: Add Tests

**File:** `tests/test_structured_logging_validator.py`

```python
"""Tests for structured logging validator."""

import tempfile
from pathlib import Path
from datadog_validator.validators.structured_logging import validate_structured_logging


def test_structured_logging_success():
    """Test validator passes with proper configuration."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create logging.yaml with JSON formatter
        logging_config = Path(tmpdir) / "logging.yaml"
        logging_config.write_text("""
formatters:
  json:
    format: json
    """)

        # Create Dockerfile with DD_LOGS_INJECTION
        dockerfile = Path(tmpdir) / "Dockerfile"
        dockerfile.write_text("ENV DD_LOGS_INJECTION=true")

        results = validate_structured_logging(tmpdir)

        assert results["structured_format"].enabled is True
        assert results["logs_injection"].enabled is True


def test_structured_logging_missing_config():
    """Test validator fails when logging.yaml missing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        results = validate_structured_logging(tmpdir)

        assert results["logging_config"].enabled is False
        assert "Create logging.yaml" in results["logging_config"].error


def test_structured_logging_no_json_formatter():
    """Test validator fails when JSON formatter not configured."""
    with tempfile.TemporaryDirectory() as tmpdir:
        logging_config = Path(tmpdir) / "logging.yaml"
        logging_config.write_text("formatters: {}")

        results = validate_structured_logging(tmpdir)

        assert results["structured_format"].enabled is False
        assert "JSON formatter" in results["structured_format"].error


def test_structured_logging_no_dd_logs_injection():
    """Test validator fails when DD_LOGS_INJECTION not set."""
    with tempfile.TemporaryDirectory() as tmpdir:
        logging_config = Path(tmpdir) / "logging.yaml"
        logging_config.write_text("formatters:\n  json:\n    format: json")

        dockerfile = Path(tmpdir) / "Dockerfile"
        dockerfile.write_text("FROM python:3.11")

        results = validate_structured_logging(tmpdir)

        assert results["logs_injection"].enabled is False
        assert "DD_LOGS_INJECTION" in results["logs_injection"].error
```

**Test patterns:**
- Use `tempfile.TemporaryDirectory()` for isolated test environments
- Test success case (all checks pass)
- Test each failure mode separately
- Verify error messages are helpful
- Keep tests fast (<1s total)

### Step 4: Integrate into CLI

**File:** `src/datadog_validator/cli.py`

```python
from datadog_validator.validators.structured_logging import validate_structured_logging

@main.command()
def check_config(service: str, service_dir: str, output: str = "terminal"):
    """Check local configuration files."""
    # ... existing code ...

    # Add new validator
    logging_results = validate_structured_logging(service_dir)
    all_results.update(logging_results)

    # ... rest of function ...
```

### Step 5: Document the Check

Update [USER_GUIDE.md](./USER_GUIDE.md) with the new check:

```markdown
#### 5. Structured Logging

**Purpose:** Ensure logs are structured (JSON) for Datadog correlation.

**Checks:**
- `logging.yaml` exists with JSON formatter
- `DD_LOGS_INJECTION=true` in Dockerfile

**Why this matters:** Structured logs enable automatic trace-log correlation in Datadog APM.
```

### Step 6: Run Full Test Suite

```bash
# Run all tests
make test

# Run linting
make check

# Test on real service
datadog-validator check-config --service communicator --service-dir ./communicator
```

---

## Adding a New Output Formatter

Output formatters present validation results in different formats (terminal, JSON, etc.).

### Step 1: Define Format Requirements

**What output format do you need?**
- Human-readable (like terminal) or machine-readable (like JSON)?
- What information must be included?
- Who is the audience (developers, automation, monitoring)?

**Example:** YAML format for configuration management tools.

### Step 2: Create Formatter Module

**File:** `src/datadog_validator/output/yaml_format.py`

```python
"""YAML output formatter."""

import yaml
from datadog_validator.api_client import FeatureCheckResult


def format_yaml(service: str, results: dict[str, FeatureCheckResult]) -> str:
    """
    Format validation results as YAML.

    Args:
        service: Service name
        results: Validation results

    Returns:
        YAML-formatted string
    """
    output = {
        "service": service,
        "checks": {},
        "summary": {
            "total": len(results),
            "passed": sum(1 for r in results.values() if r.enabled),
            "failed": sum(1 for r in results.values() if not r.enabled),
        }
    }

    for check_name, result in results.items():
        output["checks"][check_name] = {
            "enabled": result.enabled,
            "details": result.details,
            "error": result.error,
        }

    return yaml.dump(output, default_flow_style=False, sort_keys=False)
```

### Step 3: Add Tests

**File:** `tests/test_yaml_formatter.py`

```python
"""Tests for YAML formatter."""

import yaml
from datadog_validator.output.yaml_format import format_yaml
from datadog_validator.api_client import FeatureCheckResult


def test_yaml_format():
    """Test YAML formatting."""
    results = {
        "git_metadata": FeatureCheckResult(
            enabled=True,
            details="Git metadata configured"
        ),
        "hardcoded_vars": FeatureCheckResult(
            enabled=False,
            details="Hardcoded DD_ENV found",
            error="Remove hardcoded variables"
        ),
    }

    output = format_yaml("test-service", results)

    # Parse YAML to verify structure
    parsed = yaml.safe_load(output)

    assert parsed["service"] == "test-service"
    assert parsed["summary"]["total"] == 2
    assert parsed["summary"]["passed"] == 1
    assert parsed["summary"]["failed"] == 1
    assert parsed["checks"]["git_metadata"]["enabled"] is True
    assert parsed["checks"]["hardcoded_vars"]["enabled"] is False
```

### Step 4: Integrate into CLI

**File:** `src/datadog_validator/cli.py`

```python
from datadog_validator.output.yaml_format import format_yaml

@main.command()
@click.option("--output", type=click.Choice(["terminal", "json", "yaml"]), default="terminal")
def check_config(service: str, service_dir: str, output: str):
    """Check local configuration files."""
    # ... validation logic ...

    # Format output
    if output == "terminal":
        formatted = format_terminal(service, all_results)
    elif output == "json":
        formatted = format_json(service, all_results)
    elif output == "yaml":
        formatted = format_yaml(service, all_results)

    click.echo(formatted)
```

---

## Adding API Validation Checks

API validation checks query Datadog's API to verify runtime telemetry.

### Step 1: Define the Check

**What runtime behavior should be validated?**
- Which Datadog API endpoint provides this information?
- What query parameters are needed?
- How do you determine pass/fail from API response?

**Example:** Validate that custom metrics are flowing.

### Step 2: Add Method to API Client

**File:** `src/datadog_validator/api_client.py`

```python
class DatadogAPIClient:
    # ... existing methods ...

    def check_custom_metrics(self, service: str, env: str, metric_name: str) -> FeatureCheckResult:
        """
        Check if custom metric is flowing to Datadog.

        Args:
            service: Service name
            env: Environment (production, staging, dev)
            metric_name: Custom metric name to check

        Returns:
            FeatureCheckResult indicating if metric is present
        """
        query = f"avg:{metric_name}{{service:{service},env:{env}}}"

        try:
            response = requests.get(
                f"{self.base_url}/api/v1/query",
                headers=self.headers,
                params={
                    "query": query,
                    "from": int(time.time()) - 3600  # Last 1 hour
                }
            )

            if response.status_code != 200:
                return FeatureCheckResult(
                    enabled=False,
                    details=f"API query failed: HTTP {response.status_code}",
                    error=response.text
                )

            data = response.json()
            series = data.get("series", [])

            if not series:
                return FeatureCheckResult(
                    enabled=False,
                    details=f"Metric {metric_name} not found in last hour",
                    error="Check metric is being emitted and service/env tags are correct"
                )

            return FeatureCheckResult(
                enabled=True,
                details=f"Custom metric {metric_name} flowing",
                metrics_found=[metric_name]
            )

        except Exception as e:
            return FeatureCheckResult(
                enabled=False,
                details="API request failed",
                error=str(e)
            )
```

### Step 3: Add Tests (with Mocking)

**File:** `tests/test_api_client_custom_metrics.py`

```python
"""Tests for custom metrics API validation."""

from unittest.mock import Mock, patch
from datadog_validator.api_client import DatadogAPIClient


@patch('datadog_validator.api_client.requests.get')
def test_check_custom_metrics_success(mock_get):
    """Test custom metrics check passes when metric found."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "series": [{"metric": "custom.metric.name"}]
    }
    mock_get.return_value = mock_response

    client = DatadogAPIClient(api_key="test", app_key="test")
    result = client.check_custom_metrics("my-service", "production", "custom.metric.name")

    assert result.enabled is True
    assert "flowing" in result.details


@patch('datadog_validator.api_client.requests.get')
def test_check_custom_metrics_not_found(mock_get):
    """Test custom metrics check fails when metric not found."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"series": []}
    mock_get.return_value = mock_response

    client = DatadogAPIClient(api_key="test", app_key="test")
    result = client.check_custom_metrics("my-service", "production", "custom.metric.name")

    assert result.enabled is False
    assert "not found" in result.details
```

---

## Code Style Guidelines

### General Principles

1. **Ruthless simplicity** - No unnecessary abstractions
2. **Standard library first** - Avoid external dependencies when possible
3. **Type hints** - Use type annotations for all function signatures
4. **Docstrings** - Document all public functions and classes

### Formatting

```bash
# Run formatter
ruff format .

# Run linter
ruff check .

# Fix auto-fixable issues
ruff check --fix .
```

### Code Examples

**Good:**
```python
def validate_helm(service_dir: str) -> dict[str, FeatureCheckResult]:
    """
    Validate Helm chart configuration.

    Args:
        service_dir: Absolute path to service root directory

    Returns:
        Dictionary mapping check names to results
    """
    results = {}
    helm_dir = Path(service_dir) / "helm"

    if not helm_dir.exists():
        results["helm_charts"] = FeatureCheckResult(
            enabled=False,
            details="Helm directory not found",
            error="Create helm/ directory with Datadog labels"
        )
        return results

    # More checks...
    return results
```

**Avoid:**
```python
# No type hints
def validate_helm(service_dir):
    # No docstring
    r = {}  # Unclear variable name
    if not Path(service_dir + "/helm").exists():  # String concat instead of Path join
        return {"helm": {"enabled": False}}  # Inconsistent structure
```

---

## Testing Guidelines

### Test Structure

```python
def test_validator_feature():
    """Test description in imperative mood."""
    # Arrange - Set up test data
    with tempfile.TemporaryDirectory() as tmpdir:
        config_file = Path(tmpdir) / "config.yaml"
        config_file.write_text("...")

        # Act - Call validator
        results = validate_something(tmpdir)

        # Assert - Verify results
        assert results["check_name"].enabled is True
        assert "expected text" in results["check_name"].details
```

### What to Test

✅ **Do test:**
- Success cases (all checks pass)
- Each failure mode independently
- Edge cases (empty files, missing files)
- Error messages are helpful

❌ **Don't test:**
- Implementation details (internal functions)
- External APIs directly (use mocks)
- Every possible input combination (focus on meaningful cases)

### Running Tests

```bash
# Run all tests
make test

# Run specific test file
uv run pytest tests/test_dockerfile_validator.py -v

# Run specific test function
uv run pytest tests/test_dockerfile_validator.py::test_dockerfile_success -v

# Run with coverage
uv run pytest --cov=datadog_validator tests/
```

---

## Documentation Guidelines

### When to Update Docs

Update documentation when you:
- Add a new validator
- Add a new output format
- Change CLI commands
- Add new dependencies
- Fix a common issue

### Which Docs to Update

**New validator:**
- [USER_GUIDE.md](./USER_GUIDE.md) - Add check description
- [ARCHITECTURE.md](./ARCHITECTURE.md) - Document validator design
- [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) - Add common issues if applicable

**New feature:**
- [README.md](./README.md) - Update if user-facing
- [CHANGELOG.md](./CHANGELOG.md) - Add entry for next release
- [CONTRIBUTING.md](./CONTRIBUTING.md) - Update if process changes

### Writing Style

- **Present tense** ("The validator checks..." not "The validator will check...")
- **Active voice** ("Run this command" not "This command can be run")
- **Concrete examples** (show exact commands, don't use placeholders)
- **Actionable errors** ("Add X to Y" not "X is missing")

---

## Submitting Pull Requests

### Before Submitting

1. **Run full test suite:**
```bash
make test
make check
```

2. **Test on real services:**
```bash
datadog-validator check-config --service communicator --service-dir ./communicator
datadog-validator check-config --service webhooks --service-dir ./webhooks
```

3. **Update documentation** (see above)

4. **Write clear commit message:**
```
Add structured logging validator

- Checks for logging.yaml with JSON formatter
- Validates DD_LOGS_INJECTION environment variable
- Adds tests and documentation
```

### PR Description Template

```markdown
## What

Brief description of what this PR adds/fixes.

## Why

Why is this change needed? What problem does it solve?

## Changes

- Added `validate_X()` function to `validators/X.py`
- Added tests in `tests/test_X_validator.py`
- Updated USER_GUIDE.md with new check documentation

## Testing

- ✅ All tests pass (`make test`)
- ✅ Linting passes (`make check`)
- ✅ Tested on communicator service
- ✅ Tested on webhooks service

## Checklist

- [ ] Tests added
- [ ] Documentation updated
- [ ] Linting passes
- [ ] Tested on real services
```

---

## Release Process

### Versioning

Follow [Semantic Versioning](https://semver.org/):
- **MAJOR** - Breaking changes (v1.0.0 → v2.0.0)
- **MINOR** - New features, backwards compatible (v1.0.0 → v1.1.0)
- **PATCH** - Bug fixes, backwards compatible (v1.0.0 → v1.0.1)

### Creating a Release

1. **Update CHANGELOG.md:**
```markdown
## [1.1.0] - 2025-01-15

### Added
- Structured logging validator
- YAML output format

### Fixed
- Helm validator YAML parsing error
```

2. **Update version:**
```bash
# In pyproject.toml
version = "1.1.0"
```

3. **Create git tag:**
```bash
git tag -a v1.1.0 -m "Release v1.1.0"
git push origin v1.1.0
```

---

## Questions?

- **Usage:** See [USER_GUIDE.md](./USER_GUIDE.md)
- **Architecture:** See [ARCHITECTURE.md](./ARCHITECTURE.md)
- **Troubleshooting:** See [TROUBLESHOOTING.md](./TROUBLESHOOTING.md)
- **File an issue:** GitHub Issues

---

**Thank you for contributing!** Every validator and improvement makes Datadog configuration more reliable across all services.
