"""Tests for service inference validator."""

import tempfile
from pathlib import Path

from datadog_validator.validators.service_inference import validate_service_inference


class TestServiceInferenceValidator:
    """Tests for service inference validation."""

    def test_modern_service_inference(self):
        """Test detection of modern service inference configuration."""
        with tempfile.TemporaryDirectory() as tmpdir:
            service_dir = Path(tmpdir)
            deploy_dir = service_dir / "deploy" / service_dir.name / "templates"
            deploy_dir.mkdir(parents=True)

            deployment_path = deploy_dir / "deployment.yaml"
            deployment_path.write_text("""
apiVersion: apps/v1
kind: Deployment
spec:
  template:
    spec:
      containers:
      - name: my-service
        env:
        - name: DD_TRACE_REMOVE_INTEGRATION_SERVICE_NAMES_ENABLED
          value: "true"
            """)

            results = validate_service_inference(str(service_dir))

            assert results["service_inference"].enabled is True
            assert "modern service inference" in results["service_inference"].details
            assert results["service_overrides"].enabled is True

    def test_deprecated_service_mapping(self):
        """Test detection of deprecated DD_SERVICE_MAPPING."""
        with tempfile.TemporaryDirectory() as tmpdir:
            service_dir = Path(tmpdir)
            deploy_dir = service_dir / "deploy" / service_dir.name / "templates"
            deploy_dir.mkdir(parents=True)

            deployment_path = deploy_dir / "deployment.yaml"
            deployment_path.write_text("""
apiVersion: apps/v1
kind: Deployment
spec:
  template:
    spec:
      containers:
      - name: my-service
        env:
        - name: DD_SERVICE_MAPPING
          value: "redis:my-service-redis"
            """)

            results = validate_service_inference(str(service_dir))

            assert results["service_inference"].enabled is False
            assert "Deprecated DD_SERVICE_MAPPING" in results["service_inference"].details
            assert "https://docs.datadoghq.com/tracing/guide/service_overrides/" in results["service_inference"].details

    def test_deprecated_service_overrides(self):
        """Test detection of deprecated service-specific overrides."""
        with tempfile.TemporaryDirectory() as tmpdir:
            service_dir = Path(tmpdir)
            deploy_dir = service_dir / "deploy" / service_dir.name / "templates"
            deploy_dir.mkdir(parents=True)

            deployment_path = deploy_dir / "deployment.yaml"
            deployment_path.write_text("""
apiVersion: apps/v1
kind: Deployment
spec:
  template:
    spec:
      containers:
      - name: my-service
        env:
        - name: DD_REDIS_SERVICE
          value: "my-service-redis"
        - name: DD_POSTGRES_SERVICE
          value: "my-service-postgres"
            """)

            results = validate_service_inference(str(service_dir))

            assert results["service_overrides"].enabled is False
            assert "DD_REDIS_SERVICE" in results["service_overrides"].details
            assert "DD_POSTGRES_SERVICE" in results["service_overrides"].details

    def test_no_service_inference_config(self):
        """Test handling of missing service inference configuration."""
        with tempfile.TemporaryDirectory() as tmpdir:
            service_dir = Path(tmpdir)
            deploy_dir = service_dir / "deploy" / service_dir.name / "templates"
            deploy_dir.mkdir(parents=True)

            deployment_path = deploy_dir / "deployment.yaml"
            deployment_path.write_text("""
apiVersion: apps/v1
kind: Deployment
spec:
  template:
    spec:
      containers:
      - name: my-service
        env:
        - name: DD_ENV
          value: production
            """)

            results = validate_service_inference(str(service_dir))

            assert results["service_inference"].enabled is False
            assert (
                "Neither DD_SERVICE_MAPPING nor DD_TRACE_REMOVE_INTEGRATION_SERVICE_NAMES_ENABLED"
                in results["service_inference"].details
            )

    def test_missing_deployment(self):
        """Test handling of missing deployment.yaml."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = validate_service_inference(tmpdir)

            assert results["deployment_exists"].enabled is False
            assert "No deployment.yaml found" in results["deployment_exists"].details
