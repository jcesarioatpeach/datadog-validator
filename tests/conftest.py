"""Shared pytest fixtures for datadog-validator tests."""

import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from datadog_validator.api_client import FeatureCheckResult


@pytest.fixture
def feature_check_success():
    """Factory for creating successful FeatureCheckResult instances."""

    def _create(details: str = "Check passed", **kwargs: Any) -> FeatureCheckResult:
        return FeatureCheckResult(enabled=True, details=details, **kwargs)

    return _create


@pytest.fixture
def feature_check_failure():
    """Factory for creating failed FeatureCheckResult instances."""

    def _create(details: str = "Check failed", error: str | None = None, **kwargs: Any) -> FeatureCheckResult:
        return FeatureCheckResult(enabled=False, details=details, error=error, **kwargs)

    return _create


@pytest.fixture
def sample_results(feature_check_success, feature_check_failure):
    """Sample validation results for testing formatters."""
    return {
        "check_1": feature_check_success("First check passed"),
        "check_2": feature_check_failure("Second check failed", error="Fix this issue"),
        "check_3": feature_check_success("Third check passed", last_seen=datetime(2025, 1, 29, 10, 0, 0)),
    }


@pytest.fixture
def all_pass_results(feature_check_success):
    """All checks passing - success scenario."""
    return {
        "check_1": feature_check_success("Check 1 passed"),
        "check_2": feature_check_success("Check 2 passed"),
        "check_3": feature_check_success("Check 3 passed"),
    }


@pytest.fixture
def all_fail_results(feature_check_failure):
    """All checks failing - failure scenario."""
    return {
        "check_1": feature_check_failure("Check 1 failed", error="Error 1"),
        "check_2": feature_check_failure("Check 2 failed", error="Error 2"),
        "check_3": feature_check_failure("Check 3 failed", error="Error 3"),
    }


@pytest.fixture
def empty_results():
    """Empty results - edge case."""
    return {}


@pytest.fixture
def temp_service_dir():
    """Create a temporary service directory with basic structure."""
    with tempfile.TemporaryDirectory() as tmpdir:
        service_dir = Path(tmpdir)

        # Create basic service structure
        (service_dir / "Dockerfile").write_text("FROM python:3.11-slim\n")
        (service_dir / "helm").mkdir()
        (service_dir / "helm" / "Chart.yaml").write_text("name: test-service\nversion: 1.0.0\n")

        yield str(service_dir)


@pytest.fixture
def mock_api_response_success():
    """Mock successful API response with metrics found."""
    return {
        "data": {
            "attributes": {
                "series": [
                    {
                        "points": [[1640995200000, 1.0], [1640995800000, 1.5]],
                        "metric": "runtime.python.cpu.percent",
                    }
                ]
            }
        }
    }


@pytest.fixture
def mock_api_response_empty():
    """Mock API response with no data found."""
    return {"data": {"attributes": {"series": []}}}


@pytest.fixture
def mock_api_response_error():
    """Mock API response error."""
    return {"errors": ["API key invalid"]}


@pytest.fixture
def mock_logs_response_success():
    """Mock successful logs API response with trace correlation."""
    return {
        "data": [
            {
                "id": "log-1",
                "attributes": {
                    "timestamp": "2025-01-29T10:00:00Z",
                    "attributes": {"dd.trace_id": "123456789", "dd.span_id": "987654321"},
                },
            }
        ],
        "meta": {"page": {"after": None}},
    }


@pytest.fixture
def mock_logs_response_no_correlation():
    """Mock logs response without trace correlation."""
    return {
        "data": [
            {
                "id": "log-1",
                "attributes": {"timestamp": "2025-01-29T10:00:00Z", "attributes": {}},
            }
        ],
        "meta": {"page": {"after": None}},
    }
