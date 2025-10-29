"""Service inference validator for Datadog configuration."""

import re
from pathlib import Path

from datadog_validator.api_client import FeatureCheckResult


def validate_service_inference(service_dir: str) -> dict[str, FeatureCheckResult]:
    """Validate service inference configuration (check for deprecated patterns).

    Args:
        service_dir: Path to service directory

    Returns:
        Dictionary of feature check results
    """
    service_path = Path(service_dir)
    results = {}

    # Look for Helm deployment files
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

    # Read deployment file
    try:
        content = deployment_file.read_text()
    except Exception as e:
        results["deployment_readable"] = FeatureCheckResult(
            enabled=False,
            details=f"Error reading deployment.yaml: {e}",
            error=str(e),
        )
        return results

    # Check for deprecated DD_SERVICE_MAPPING
    has_service_mapping = bool(re.search(r"DD_SERVICE_MAPPING", content))

    if has_service_mapping:
        results["service_inference"] = FeatureCheckResult(
            enabled=False,
            details=(
                "Deprecated DD_SERVICE_MAPPING found. "
                "Use DD_TRACE_REMOVE_INTEGRATION_SERVICE_NAMES_ENABLED=true for modern service inference. "
                "See: https://docs.datadoghq.com/tracing/guide/service_overrides/"
            ),
        )
    else:
        # Check if modern service inference is configured
        # Use DOTALL to match across lines in YAML
        has_modern_inference = bool(
            re.search(
                r"DD_TRACE_REMOVE_INTEGRATION_SERVICE_NAMES_ENABLED.*[\"']?true[\"']?",
                content,
                re.IGNORECASE | re.DOTALL,
            )
        )

        if has_modern_inference:
            results["service_inference"] = FeatureCheckResult(
                enabled=True,
                details="Using modern service inference (DD_TRACE_REMOVE_INTEGRATION_SERVICE_NAMES_ENABLED=true)",
            )
        else:
            results["service_inference"] = FeatureCheckResult(
                enabled=False,
                details=(
                    "Neither DD_SERVICE_MAPPING nor DD_TRACE_REMOVE_INTEGRATION_SERVICE_NAMES_ENABLED found. "
                    "Consider enabling modern service inference with "
                    "DD_TRACE_REMOVE_INTEGRATION_SERVICE_NAMES_ENABLED=true"
                ),
            )

    # Check for specific service name overrides (DD_REDIS_SERVICE, etc.)
    service_overrides = []
    for integration in ["REDIS", "POSTGRES", "MYSQL", "MONGODB", "ELASTICSEARCH", "KAFKA"]:
        pattern = f"DD_{integration}_SERVICE"
        if re.search(pattern, content):
            service_overrides.append(pattern)

    if service_overrides:
        results["service_overrides"] = FeatureCheckResult(
            enabled=False,
            details=(
                f"Deprecated service-specific overrides found: {', '.join(service_overrides)}. "
                "Use modern service inference instead."
            ),
        )
    else:
        results["service_overrides"] = FeatureCheckResult(
            enabled=True,
            details="No deprecated service-specific overrides (good)",
        )

    return results
