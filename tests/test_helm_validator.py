"""Tests for helm validator."""

import tempfile
from pathlib import Path

import pytest

from datadog_validator.validators.helm import validate_helm


class TestHelmValidator:
    """Tests for Helm chart validation."""

    def test_good_deployment(self):
        """Test validation of a properly configured deployment."""
        with tempfile.TemporaryDirectory() as tmpdir:
            service_dir = Path(tmpdir)
            deploy_dir = service_dir / "deploy" / service_dir.name / "templates"
            deploy_dir.mkdir(parents=True)

            deployment_path = deploy_dir / "deployment.yaml"
            deployment_path.write_text("""
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-service
  labels:
    tags.datadoghq.com/env: "{{ .Values.env.FLASK_ENV }}"
    tags.datadoghq.com/service: "{{ .Chart.Name }}"
    tags.datadoghq.com/version: "{{ .Values.image.tag }}"
spec:
  template:
    spec:
      containers:
      - name: my-service
        env:
        - name: DD_ENV
          valueFrom:
            fieldRef:
              fieldPath: metadata.labels['tags.datadoghq.com/env']
        - name: DD_SERVICE
          valueFrom:
            fieldRef:
              fieldPath: metadata.labels['tags.datadoghq.com/service']
        - name: DD_VERSION
          valueFrom:
            fieldRef:
              fieldPath: metadata.labels['tags.datadoghq.com/version']
            """)

            results = validate_helm(str(service_dir))

            assert results["deployment_exists"].enabled is True
            assert results["unified_service_tagging"].enabled is True
            assert results["downward_api"].enabled is True

    def test_missing_unified_service_tagging(self):
        """Test detection of missing Unified Service Tagging labels."""
        with tempfile.TemporaryDirectory() as tmpdir:
            service_dir = Path(tmpdir)
            deploy_dir = service_dir / "deploy" / service_dir.name / "templates"
            deploy_dir.mkdir(parents=True)

            deployment_path = deploy_dir / "deployment.yaml"
            deployment_path.write_text("""
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-service
spec:
  template:
    spec:
      containers:
      - name: my-service
        env:
        - name: DD_ENV
          value: production
            """)

            results = validate_helm(str(service_dir))

            assert results["deployment_exists"].enabled is True
            assert results["unified_service_tagging"].enabled is False
            assert "Missing Unified Service Tagging labels" in results["unified_service_tagging"].details

    def test_hardcoded_dd_vars(self):
        """Test detection of hardcoded DD_* variables."""
        with tempfile.TemporaryDirectory() as tmpdir:
            service_dir = Path(tmpdir)
            deploy_dir = service_dir / "deploy" / service_dir.name / "templates"
            deploy_dir.mkdir(parents=True)

            deployment_path = deploy_dir / "deployment.yaml"
            deployment_path.write_text("""
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-service
  labels:
    tags.datadoghq.com/env: production
    tags.datadoghq.com/service: my-service
    tags.datadoghq.com/version: "1.0.0"
spec:
  template:
    spec:
      containers:
      - name: my-service
        env:
        - name: DD_ENV
          value: production
        - name: DD_SERVICE
          value: my-service
        - name: DD_VERSION
          value: "1.0.0"
            """)

            results = validate_helm(str(service_dir))

            assert results["deployment_exists"].enabled is True
            assert results["unified_service_tagging"].enabled is True
            assert results["downward_api"].enabled is False
            assert "Hardcoded variables" in results["downward_api"].details

    def test_missing_deployment(self):
        """Test handling of missing deployment.yaml."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = validate_helm(tmpdir)

            assert results["deployment_exists"].enabled is False
            assert "No deployment.yaml found" in results["deployment_exists"].details
