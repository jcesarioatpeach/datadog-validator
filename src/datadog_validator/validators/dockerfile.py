"""Dockerfile validator for Datadog configuration."""

import re
from pathlib import Path

from datadog_validator.api_client import FeatureCheckResult


def validate_dockerfile(service_dir: str) -> dict[str, FeatureCheckResult]:
    """Validate Dockerfile for Datadog configuration.

    Args:
        service_dir: Path to service directory

    Returns:
        Dictionary of feature check results
    """
    service_path = Path(service_dir)
    dockerfile_path = service_path / "Dockerfile"

    results = {}

    # Check if Dockerfile exists
    if not dockerfile_path.exists():
        results["dockerfile_exists"] = FeatureCheckResult(
            enabled=False,
            details=f"Dockerfile not found at {dockerfile_path}",
        )
        return results

    results["dockerfile_exists"] = FeatureCheckResult(
        enabled=True,
        details="Dockerfile found",
    )

    # Read Dockerfile
    try:
        content = dockerfile_path.read_text()
    except Exception as e:
        results["dockerfile_readable"] = FeatureCheckResult(
            enabled=False,
            details=f"Error reading Dockerfile: {e}",
            error=str(e),
        )
        return results

    # Check for DD_GIT_* variables (source code linking)
    has_git_repo = bool(re.search(r"DD_GIT_REPOSITORY_URL", content))
    has_git_commit = bool(re.search(r"DD_GIT_COMMIT_SHA", content))

    if has_git_repo and has_git_commit:
        results["git_metadata"] = FeatureCheckResult(
            enabled=True,
            details="DD_GIT_REPOSITORY_URL and DD_GIT_COMMIT_SHA configured",
        )
    elif has_git_repo or has_git_commit:
        results["git_metadata"] = FeatureCheckResult(
            enabled=False,
            details="Partial git metadata (need both DD_GIT_REPOSITORY_URL and DD_GIT_COMMIT_SHA)",
        )
    else:
        results["git_metadata"] = FeatureCheckResult(
            enabled=False,
            details="No git metadata found (missing DD_GIT_REPOSITORY_URL and DD_GIT_COMMIT_SHA)",
        )

    # Check for hardcoded DD_ENV, DD_SERVICE, DD_VERSION (anti-pattern)
    # These should use downward API from K8s labels, not be hardcoded in Dockerfile
    hardcoded_vars = []
    if re.search(r"ENV\s+DD_ENV\s*=", content):
        hardcoded_vars.append("DD_ENV")
    if re.search(r"ENV\s+DD_SERVICE\s*=", content):
        hardcoded_vars.append("DD_SERVICE")
    if re.search(r"ENV\s+DD_VERSION\s*=", content):
        hardcoded_vars.append("DD_VERSION")

    if hardcoded_vars:
        results["hardcoded_vars"] = FeatureCheckResult(
            enabled=False,
            details=f"Hardcoded variables in Dockerfile (should use K8s downward API): {', '.join(hardcoded_vars)}",
        )
    else:
        results["hardcoded_vars"] = FeatureCheckResult(
            enabled=True,
            details="No hardcoded DD_ENV/DD_SERVICE/DD_VERSION (good - should come from K8s)",
        )

    return results
