"""Helm chart validator for Datadog configuration."""

import re
from pathlib import Path

import yaml

from datadog_validator.api_client import FeatureCheckResult


def validate_helm(service_dir: str) -> dict[str, FeatureCheckResult]:
    """Validate Helm charts for Datadog configuration.

    Args:
        service_dir: Path to service directory

    Returns:
        Dictionary of feature check results
    """
    service_path = Path(service_dir)
    results = {}

    # Look for Helm deployment files
    # Common locations: deploy/{service}/templates/deployment.yaml or charts/{service}/templates/deployment.yaml
    deployment_paths = [
        service_path / "deploy" / service_path.name / "templates" / "deployment.yaml",
        service_path / "charts" / service_path.name / "templates" / "deployment.yaml",
        service_path / "helm" / "templates" / "deployment.yaml",
    ]

    # Also check subdirectories
    deploy_dirs = list(service_path.glob("deploy/*/templates/deployment.yaml"))
    chart_dirs = list(service_path.glob("charts/*/templates/deployment.yaml"))
    deployment_paths.extend(deploy_dirs)
    deployment_paths.extend(chart_dirs)

    deployment_file = None
    for path in deployment_paths:
        if path.exists():
            deployment_file = path
            break

    if not deployment_file:
        results["deployment_exists"] = FeatureCheckResult(
            enabled=False,
            details=f"No deployment.yaml found in {service_dir}",
        )
        return results

    results["deployment_exists"] = FeatureCheckResult(
        enabled=True,
        details=f"Found deployment.yaml at {deployment_file.relative_to(service_path)}",
    )

    # Read and parse deployment file
    try:
        content = deployment_file.read_text()
        # Don't parse as YAML since it has templating - just use regex
    except Exception as e:
        results["deployment_readable"] = FeatureCheckResult(
            enabled=False,
            details=f"Error reading deployment.yaml: {e}",
            error=str(e),
        )
        return results

    # Check for Unified Service Tagging labels
    has_env_label = bool(re.search(r"tags\.datadoghq\.com/env", content))
    has_service_label = bool(re.search(r"tags\.datadoghq\.com/service", content))
    has_version_label = bool(re.search(r"tags\.datadoghq\.com/version", content))

    if has_env_label and has_service_label and has_version_label:
        results["unified_service_tagging"] = FeatureCheckResult(
            enabled=True,
            details="All Unified Service Tagging labels present (tags.datadoghq.com/*)",
        )
    else:
        missing = []
        if not has_env_label:
            missing.append("env")
        if not has_service_label:
            missing.append("service")
        if not has_version_label:
            missing.append("version")
        results["unified_service_tagging"] = FeatureCheckResult(
            enabled=False,
            details=f"Missing Unified Service Tagging labels: {', '.join(missing)}",
        )

    # Check for downward API usage
    has_dd_env_downward = bool(re.search(r"DD_ENV.*fieldRef.*tags\.datadoghq\.com/env", content, re.DOTALL))
    has_dd_service_downward = bool(re.search(r"DD_SERVICE.*fieldRef.*tags\.datadoghq\.com/service", content, re.DOTALL))
    has_dd_version_downward = bool(re.search(r"DD_VERSION.*fieldRef.*tags\.datadoghq\.com/version", content, re.DOTALL))

    if has_dd_env_downward and has_dd_service_downward and has_dd_version_downward:
        results["downward_api"] = FeatureCheckResult(
            enabled=True,
            details="Using downward API for DD_ENV, DD_SERVICE, DD_VERSION",
        )
    else:
        # Check if they're hardcoded instead
        has_hardcoded_env = bool(re.search(r"name:\s+DD_ENV\s+value:", content))
        has_hardcoded_service = bool(re.search(r"name:\s+DD_SERVICE\s+value:", content))
        has_hardcoded_version = bool(re.search(r"name:\s+DD_VERSION\s+value:", content))

        if has_hardcoded_env or has_hardcoded_service or has_hardcoded_version:
            hardcoded = []
            if has_hardcoded_env:
                hardcoded.append("DD_ENV")
            if has_hardcoded_service:
                hardcoded.append("DD_SERVICE")
            if has_hardcoded_version:
                hardcoded.append("DD_VERSION")
            results["downward_api"] = FeatureCheckResult(
                enabled=False,
                details=f"Hardcoded variables (should use downward API): {', '.join(hardcoded)}",
            )
        else:
            results["downward_api"] = FeatureCheckResult(
                enabled=False,
                details="DD_ENV/DD_SERVICE/DD_VERSION not configured (neither downward API nor hardcoded)",
            )

    return results
