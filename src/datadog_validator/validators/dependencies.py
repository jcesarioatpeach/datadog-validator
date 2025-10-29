"""Dependencies validator for Datadog libraries."""

import re
from pathlib import Path

from datadog_validator.api_client import FeatureCheckResult


def validate_dependencies(service_dir: str) -> dict[str, FeatureCheckResult]:
    """Validate Datadog library dependencies.

    Supports both Python (ddtrace) and Go (dd-trace-go) services.

    Args:
        service_dir: Path to service directory

    Returns:
        Dictionary of feature check results
    """
    service_path = Path(service_dir)

    # Check if it's a Go service (has go.mod)
    if (service_path / "go.mod").exists():
        return _validate_go_dependencies(service_path)

    # Otherwise check Python dependencies
    python_result = _validate_python_dependencies(service_path)
    if python_result:
        return python_result

    # No dependency file found
    return {
        "dependencies_exist": FeatureCheckResult(
            enabled=False,
            details="No dependency file found (Pipfile, requirements.txt, pyproject.toml, or go.mod)",
        )
    }


def _validate_python_dependencies(service_path: Path) -> dict[str, FeatureCheckResult] | None:
    """Validate Python dependencies (ddtrace)."""
    results = {}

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

    else:
        # No Python dependency files found
        return None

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


def _validate_go_dependencies(service_path: Path) -> dict[str, FeatureCheckResult]:
    """Validate Go dependencies (dd-trace-go)."""
    results = {}

    go_mod_path = service_path / "go.mod"

    if not go_mod_path.exists():
        results["dependencies_exist"] = FeatureCheckResult(
            enabled=False,
            details="go.mod not found",
        )
        return results

    try:
        content = go_mod_path.read_text()
    except Exception as e:
        results["dependencies_readable"] = FeatureCheckResult(
            enabled=False,
            details=f"Error reading go.mod: {e}",
            error=str(e),
        )
        return results

    # Look for dd-trace-go
    # gopkg.in/DataDog/dd-trace-go.v1 v1.69.1 (old import path)
    # github.com/DataDog/dd-trace-go/v2 v2.0.0 (new import path)
    match_v1 = re.search(r"gopkg\.in/DataDog/dd-trace-go\.v1\s+v([\d.]+)", content)
    match_v2 = re.search(r"github\.com/DataDog/dd-trace-go/v2\s+v([\d.]+)", content)

    if match_v2:
        # Modern v2 import path
        version = match_v2.group(1)
        results["dd_trace_go_version"] = FeatureCheckResult(
            enabled=True,
            details=f"dd-trace-go v{version} in go.mod (modern v2 import path - excellent)",
        )
    elif match_v1:
        # Old v1 import path
        version = match_v1.group(1)
        try:
            version_parts = version.split(".")
            major = int(version_parts[0])
            minor = int(version_parts[1]) if len(version_parts) > 1 else 0

            if major >= 1 and minor >= 60:
                results["dd_trace_go_version"] = FeatureCheckResult(
                    enabled=True,
                    details=f"dd-trace-go v{version} in go.mod (good version, but consider migrating to v2 import path)",
                )
            else:
                results["dd_trace_go_version"] = FeatureCheckResult(
                    enabled=False,
                    details=f"dd-trace-go v{version} in go.mod (old version, upgrade to >= v1.60.0 or migrate to v2)",
                )
        except (ValueError, IndexError):
            results["dd_trace_go_version"] = FeatureCheckResult(
                enabled=False,
                details=f"dd-trace-go v{version} in go.mod (couldn't parse version)",
            )
    else:
        results["dd_trace_go_version"] = FeatureCheckResult(
            enabled=False,
            details="dd-trace-go not found in go.mod",
        )

    return results
