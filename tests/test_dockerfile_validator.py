"""Tests for dockerfile validator."""

import tempfile
from pathlib import Path

import pytest

from datadog_validator.validators.dockerfile import validate_dockerfile


class TestDockerfileValidator:
    """Tests for Dockerfile validation."""

    def test_good_dockerfile(self):
        """Test validation of a properly configured Dockerfile."""
        # Create temporary directory with good Dockerfile
        with tempfile.TemporaryDirectory() as tmpdir:
            dockerfile_path = Path(tmpdir) / "Dockerfile"
            dockerfile_path.write_text("""
FROM python:3.11-slim

# Datadog source code correlation
ARG DD_GIT_REPOSITORY_URL
ARG DD_GIT_COMMIT_SHA
ENV DD_GIT_REPOSITORY_URL=${DD_GIT_REPOSITORY_URL}
ENV DD_GIT_COMMIT_SHA=${DD_GIT_COMMIT_SHA}

WORKDIR /app
COPY . /app

RUN pip install -r requirements.txt

CMD ["python", "app.py"]
            """)

            results = validate_dockerfile(tmpdir)

            assert results["dockerfile_exists"].enabled is True
            assert results["git_metadata"].enabled is True
            assert "DD_GIT_REPOSITORY_URL and DD_GIT_COMMIT_SHA" in results["git_metadata"].details
            assert results["hardcoded_vars"].enabled is True
            assert "should come from K8s" in results["hardcoded_vars"].details

    def test_bad_dockerfile_hardcoded_vars(self):
        """Test detection of hardcoded DD_* variables."""
        with tempfile.TemporaryDirectory() as tmpdir:
            dockerfile_path = Path(tmpdir) / "Dockerfile"
            dockerfile_path.write_text("""
FROM python:3.11-slim

# Bad: Hardcoded Datadog env vars (should use K8s downward API)
ENV DD_ENV=production
ENV DD_SERVICE=my-service
ENV DD_VERSION=1.0.0

WORKDIR /app
CMD ["python", "app.py"]
            """)

            results = validate_dockerfile(tmpdir)

            assert results["dockerfile_exists"].enabled is True
            assert results["hardcoded_vars"].enabled is False
            assert "DD_ENV" in results["hardcoded_vars"].details
            assert "DD_SERVICE" in results["hardcoded_vars"].details
            assert "DD_VERSION" in results["hardcoded_vars"].details

    def test_missing_git_metadata(self):
        """Test detection of missing git metadata."""
        with tempfile.TemporaryDirectory() as tmpdir:
            dockerfile_path = Path(tmpdir) / "Dockerfile"
            dockerfile_path.write_text("""
FROM python:3.11-slim

WORKDIR /app
CMD ["python", "app.py"]
            """)

            results = validate_dockerfile(tmpdir)

            assert results["dockerfile_exists"].enabled is True
            assert results["git_metadata"].enabled is False
            assert "No git metadata" in results["git_metadata"].details

    def test_partial_git_metadata(self):
        """Test detection of partial git metadata."""
        with tempfile.TemporaryDirectory() as tmpdir:
            dockerfile_path = Path(tmpdir) / "Dockerfile"
            dockerfile_path.write_text("""
FROM python:3.11-slim

ARG DD_GIT_REPOSITORY_URL
ENV DD_GIT_REPOSITORY_URL=${DD_GIT_REPOSITORY_URL}

WORKDIR /app
CMD ["python", "app.py"]
            """)

            results = validate_dockerfile(tmpdir)

            assert results["dockerfile_exists"].enabled is True
            assert results["git_metadata"].enabled is False
            assert "Partial git metadata" in results["git_metadata"].details

    def test_missing_dockerfile(self):
        """Test handling of missing Dockerfile."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = validate_dockerfile(tmpdir)

            assert results["dockerfile_exists"].enabled is False
            assert "Dockerfile not found" in results["dockerfile_exists"].details

    def test_unreadable_dockerfile(self, monkeypatch):
        """Test handling of unreadable Dockerfile."""
        with tempfile.TemporaryDirectory() as tmpdir:
            dockerfile_path = Path(tmpdir) / "Dockerfile"
            dockerfile_path.write_text("FROM python:3.11-slim")

            # Mock read_text to raise an exception
            def mock_read_text():
                raise PermissionError("Permission denied")

            monkeypatch.setattr(Path, "read_text", lambda self: mock_read_text())

            results = validate_dockerfile(tmpdir)

            assert results["dockerfile_readable"].enabled is False
            assert "Error reading Dockerfile" in results["dockerfile_readable"].details
