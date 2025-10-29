"""JSON output formatter for validation results."""

import json
from datetime import datetime
from typing import Any

from datadog_validator.api_client import FeatureCheckResult


def _serialize_datetime(obj: Any) -> Any:
    """Serialize datetime objects to ISO format strings.

    Args:
        obj: Object to serialize

    Returns:
        ISO format string if datetime, otherwise the object itself
    """
    if isinstance(obj, datetime):
        return obj.isoformat()
    return obj


def format_json(
    service: str,
    environments: dict[str, dict[str, FeatureCheckResult]],
) -> str:
    """Format validation results as JSON.

    Args:
        service: Service name
        environments: Dictionary mapping environment names to feature results

    Returns:
        JSON string with validation results
    """
    output = {
        "service": service,
        "timestamp": datetime.now().isoformat(),
        "environments": {},
        "summary": {
            "total_checks": 0,
            "passed": 0,
            "failed": 0,
            "warnings": 0,
        },
    }

    for env_name, features in environments.items():
        env_results = {}

        for feature_name, result in features.items():
            env_results[feature_name] = {
                "enabled": result.enabled,
                "details": result.details,
                "last_seen": _serialize_datetime(result.last_seen),
            }

            if result.metrics_found:
                env_results[feature_name]["metrics_found"] = result.metrics_found

            if result.error:
                env_results[feature_name]["error"] = result.error

            # Update summary
            output["summary"]["total_checks"] += 1
            if result.enabled:
                output["summary"]["passed"] += 1
            elif result.error:
                output["summary"]["warnings"] += 1
            else:
                output["summary"]["failed"] += 1

        output["environments"][env_name] = env_results

    return json.dumps(output, indent=2)
