"""Dependencies validator for Datadog libraries."""

import re
from pathlib import Path

from datadog_validator.api_client import FeatureCheckResult


def validate_dependencies(service_dir: str) -> dict[str, FeatureCheckResult]:
    """Validate Datadog library dependencies.

    Args:
        service_dir: Path to service directory

    Returns:
        Dictionary of feature check results
    """
    service_path = Path(service_dir)
    results = {}

    # Check for Python dependencies (Pipfile or requirements.txt or pyproject.toml)
    pipfile_path = service_path / "Pipfile"
    requirements_path = service_path / "requirements.txt"
    pyproject_path = service_path / "pyproject.toml"

    ddtrace_version = None
    dependency_file = None

    # Try Pipfile first
    if pipfile_path.exists():
        dependency_file = "Pipfile"
        try:
            content = pipfile_path.read_text()
            # Look for ddtrace = "==X.Y.Z" or ddtrace = ">=X.Y.Z"
            match = re.search(r'ddtrace\s*=\s*["\']([^"\']+)["\']', content)
            if match:
                ddtrace_version = match.group(1)
        except Exception as e:
            results["dependencies_readable"] = FeatureCheckResult(
                enabled=False,
                details=f"Error reading Pipfile: {e}",
                error=str(e),
            )
            return results

    # Try requirements.txt
    elif requirements_path.exists():
        dependency_file = "requirements.txt"
        try:
            content = requirements_path.read_text()
            # Look for ddtrace==X.Y.Z or ddtrace>=X.Y.Z
            match = re.search(r"ddtrace([=<>]+)([\d.]+)", content)
            if match:
                ddtrace_version = match.group(2)
        except Exception as e:
            results["dependencies_readable"] = FeatureCheckResult(
                enabled=False,
                details=f"Error reading requirements.txt: {e}",
                error=str(e),
            )
            return results

    # Try pyproject.toml
    elif pyproject_path.exists():
        dependency_file = "pyproject.toml"
        try:
            content = pyproject_path.read_text()
            # Look for ddtrace = "X.Y.Z" or "ddtrace==X.Y.Z" in dependencies list
            match = re.search(r'ddtrace["\s]*[=<>]+["\s]*([\d.]+)', content)
            if match:
                ddtrace_version = match.group(1)
        except Exception as e:
            results["dependencies_readable"] = FeatureCheckResult(
                enabled=False,
                details=f"Error reading pyproject.toml: {e}",
                error=str(e),
            )
            return results

    if not dependency_file:
        results["dependencies_exist"] = FeatureCheckResult(
            enabled=False,
            details="No dependency file found (Pipfile, requirements.txt, or pyproject.toml)",
        )
        return results

    if ddtrace_version:
        # Parse version to check if it's recent
        # ddtrace >= 2.0.0 is recommended for modern features
        try:
            version_parts = ddtrace_version.strip("=<>~").split(".")
            major = int(version_parts[0])
            minor = int(version_parts[1]) if len(version_parts) > 1 else 0

            if major >= 2 or (major == 1 and minor >= 20):
                results["ddtrace_version"] = FeatureCheckResult(
                    enabled=True,
                    details=f"ddtrace version {ddtrace_version} in {dependency_file} (good version)",
                )
            else:
                results["ddtrace_version"] = FeatureCheckResult(
                    enabled=False,
                    details=f"ddtrace version {ddtrace_version} in {dependency_file} (consider upgrading to >= 2.0.0)",
                )
        except (ValueError, IndexError):
            results["ddtrace_version"] = FeatureCheckResult(
                enabled=False,
                details=f"ddtrace version {ddtrace_version} in {dependency_file} (couldn't parse version)",
            )
    else:
        results["ddtrace_version"] = FeatureCheckResult(
            enabled=False,
            details=f"ddtrace not found in {dependency_file}",
        )

    return results
