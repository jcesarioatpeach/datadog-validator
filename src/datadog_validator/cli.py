"""CLI interface for datadog-validator."""

import click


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
def validate(service: str, envs: str, output: str, api_key: str | None, app_key: str | None) -> None:
    """Validate Datadog telemetry configuration via API."""
    click.echo(f"Validating service: {service}")
    click.echo(f"Environments: {envs}")
    click.echo(f"Output format: {output}")

    if not api_key or not app_key:
        click.echo("Error: DD_API_KEY and DD_APP_KEY must be set", err=True)
        raise click.Abort()

    # TODO: Implement validation logic
    click.echo("Validation not yet implemented")


@main.command()
@click.option("--service", required=True, help="Service name")
@click.option("--service-dir", required=True, help="Path to service directory")
@click.option("--output", type=click.Choice(["terminal", "json"]), default="terminal", help="Output format")
def check_config(service: str, service_dir: str, output: str) -> None:
    """Check local configuration files (Dockerfile, Helm charts, etc.)."""
    click.echo(f"Checking config for service: {service}")
    click.echo(f"Service directory: {service_dir}")
    click.echo(f"Output format: {output}")

    # TODO: Implement local config checks
    click.echo("Config check not yet implemented")


if __name__ == "__main__":
    main()
