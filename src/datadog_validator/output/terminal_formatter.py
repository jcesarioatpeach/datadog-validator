"""Terminal output formatter for validation results."""

from datadog_validator.api_client import FeatureCheckResult


def format_terminal(
    service: str,
    environments: dict[str, dict[str, FeatureCheckResult]],
) -> str:
    """Format validation results for terminal output.

    Args:
        service: Service name
        environments: Dictionary mapping environment names to feature results

    Returns:
        Formatted string for terminal display
    """
    lines = []
    lines.append(f"\n{'=' * 80}")
    lines.append(f"Datadog Telemetry Validation Report: {service}")
    lines.append(f"{'=' * 80}\n")

    total_checks = 0
    total_passed = 0
    total_failed = 0
    total_warnings = 0

    for env_name, features in environments.items():
        lines.append(f"\nEnvironment: {env_name}")
        lines.append(f"{'-' * 80}")

        for feature_name, result in features.items():
            total_checks += 1

            # Format feature name
            display_name = feature_name.replace("_", " ").title()

            # Status icon and color
            if result.enabled:
                status = "✓"
                total_passed += 1
            elif result.error:
                status = "⚠"
                total_warnings += 1
            else:
                status = "✗"
                total_failed += 1

            lines.append(f"\n  {status} {display_name}")
            lines.append(f"    Status: {'ENABLED' if result.enabled else 'DISABLED'}")
            lines.append(f"    Details: {result.details}")

            if result.last_seen:
                lines.append(f"    Last Seen: {result.last_seen.strftime('%Y-%m-%d %H:%M:%S')}")

            if result.metrics_found:
                lines.append(f"    Metrics: {', '.join(result.metrics_found)}")

            if result.error:
                lines.append(f"    Error: {result.error}")

    # Summary
    lines.append(f"\n{'=' * 80}")
    lines.append("Summary")
    lines.append(f"{'=' * 80}")
    lines.append(f"Total Checks: {total_checks}")
    lines.append(f"Passed: {total_passed}")
    lines.append(f"Failed: {total_failed}")
    lines.append(f"Warnings: {total_warnings}")

    pass_rate = (total_passed / total_checks * 100) if total_checks > 0 else 0
    lines.append(f"Pass Rate: {pass_rate:.1f}%")
    lines.append("")

    return "\n".join(lines)
