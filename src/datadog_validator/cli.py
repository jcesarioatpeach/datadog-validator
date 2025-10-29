"""CLI interface for datadog-validator."""

import logging

import click

from datadog_validator.api_client import DatadogAPIClient
from datadog_validator.output import format_json, format_terminal
from datadog_validator.validators import (
    validate_dependencies,
    validate_dockerfile,
    validate_helm,
    validate_service_inference,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@click.group()
@click.version_option()
def main() -> None:
    """Datadog telemetry configuration validator."""
    pass


@main.command()
@click.option("--service", required=True, help="Service name to validate")
@click.option("--envs", required=True, help="Comma-separated list of environments (e.g., dev,sandbox,prod)")
@click.option("--output", type=click.Choice(["terminal", "json"]), default="terminal", help="Output format")
@click.option("--api-key", envvar="DD_API_KEY", help="Datadog API key (or set DD_API_KEY env var)")
@click.option("--app-key", envvar="DD_APP_KEY", help="Datadog App key (or set DD_APP_KEY env var)")
@click.option("--time-range", default="1h", help="Time range for queries (e.g., 1h, 6h, 24h)")
def validate(
    service: str,
    envs: str,
    output: str,
    api_key: str | None,
    app_key: str | None,
    time_range: str,
) -> None:
    """Validate Datadog telemetry configuration via API."""
    if not api_key or not app_key:
        click.echo("Error: DD_API_KEY and DD_APP_KEY must be set", err=True)
        raise click.Abort()

    # Parse environments
    env_list = [e.strip() for e in envs.split(",")]

    # Parse time range (for future use in API queries)
    _parse_time_range(time_range)

    # Create API client
    client = DatadogAPIClient(api_key=api_key, app_key=app_key)

    # Validate each environment
    all_results = {}
    for env in env_list:
        click.echo(f"Validating {service} in {env}...", err=True)
        results = client.validate_service(service=service, env=env)
        all_results[env] = results

    # Format and output results
    if output == "json":
        output_text = format_json(service=service, environments=all_results)
    else:
        output_text = format_terminal(service=service, environments=all_results)

    click.echo(output_text)


@main.command()
@click.option("--service", required=True, help="Service name")
@click.option("--service-dir", required=True, help="Path to service directory")
@click.option("--output", type=click.Choice(["terminal", "json"]), default="terminal", help="Output format")
def check_config(service: str, service_dir: str, output: str) -> None:
    """Check local configuration files (Dockerfile, Helm charts, etc.)."""
    click.echo(f"Checking local configuration for: {service}", err=True)
    click.echo(f"Service directory: {service_dir}", err=True)
    click.echo("", err=True)

    # Run all local validators
    all_results = {}

    # Dockerfile validation
    click.echo("Checking Dockerfile...", err=True)
    dockerfile_results = validate_dockerfile(service_dir)
    all_results.update(dockerfile_results)

    # Helm chart validation
    click.echo("Checking Helm charts...", err=True)
    helm_results = validate_helm(service_dir)
    all_results.update(helm_results)

    # Dependencies validation
    click.echo("Checking dependencies...", err=True)
    dependencies_results = validate_dependencies(service_dir)
    all_results.update(dependencies_results)

    # Service inference validation
    click.echo("Checking service inference configuration...", err=True)
    service_inference_results = validate_service_inference(service_dir)
    all_results.update(service_inference_results)

    click.echo("", err=True)

    # Format results as a single "local" environment
    environments = {"local": all_results}

    # Format and output results
    if output == "json":
        output_text = format_json(service=service, environments=environments)
    else:
        output_text = format_terminal(service=service, environments=environments)

    click.echo(output_text)

    # Exit with error code if any checks failed
    failed_count = sum(1 for result in all_results.values() if not result.enabled)
    if failed_count > 0:
        raise click.exceptions.Exit(1)


def _parse_time_range(time_range: str) -> int:
    """Parse time range string to hours.

    Args:
        time_range: Time range string (e.g., "1h", "6h", "24h", "7d")

    Returns:
        Number of hours

    Raises:
        click.UsageError: If time range format is invalid
    """
    time_range = time_range.lower().strip()

    try:
        if time_range.endswith("h"):
            return int(time_range[:-1])
        elif time_range.endswith("d"):
            return int(time_range[:-1]) * 24
        else:
            return int(time_range)  # Assume hours if no unit
    except ValueError:
        raise click.UsageError(f"Invalid time range format: {time_range}. Use format like '1h', '24h', '7d'")


if __name__ == "__main__":
    main()
