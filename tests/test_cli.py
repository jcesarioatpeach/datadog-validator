"""Tests for CLI commands."""

from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from datadog_validator.api_client import FeatureCheckResult
from datadog_validator.cli import _parse_time_range, main


class TestValidateCommand:
    """Tests for the validate command."""

    @pytest.fixture
    def runner(self):
        """Create CLI test runner."""
        return CliRunner()

    @patch("datadog_validator.cli.DatadogAPIClient")
    def test_validate_basic(self, mock_client_class, runner):
        """Test basic validate command execution."""
        # Mock the API client
        mock_client = MagicMock()
        mock_client.validate_service.return_value = {
            "runtime_metrics": FeatureCheckResult(True, "Runtime metrics OK"),
            "log_correlation": FeatureCheckResult(True, "Log correlation OK"),
        }
        mock_client_class.return_value = mock_client

        result = runner.invoke(
            main,
            [
                "validate",
                "--service",
                "test-service",
                "--envs",
                "prod",
                "--api-key",
                "test-api-key",
                "--app-key",
                "test-app-key",
            ],
        )

        assert result.exit_code == 0
        assert "test-service" in result.output
        mock_client.validate_service.assert_called_once_with(service="test-service", env="prod")

    @patch("datadog_validator.cli.DatadogAPIClient")
    def test_validate_multiple_environments(self, mock_client_class, runner):
        """Test validate with multiple environments."""
        mock_client = MagicMock()
        mock_client.validate_service.return_value = {
            "runtime_metrics": FeatureCheckResult(True, "OK"),
        }
        mock_client_class.return_value = mock_client

        result = runner.invoke(
            main,
            [
                "validate",
                "--service",
                "test-service",
                "--envs",
                "dev,staging,prod",
                "--api-key",
                "test-key",
                "--app-key",
                "test-app",
            ],
        )

        assert result.exit_code == 0
        # Should call validate_service 3 times (one per environment)
        assert mock_client.validate_service.call_count == 3

    @patch("datadog_validator.cli.DatadogAPIClient")
    def test_validate_json_output(self, mock_client_class, runner):
        """Test validate with JSON output format."""
        mock_client = MagicMock()
        mock_client.validate_service.return_value = {
            "runtime_metrics": FeatureCheckResult(True, "OK"),
        }
        mock_client_class.return_value = mock_client

        result = runner.invoke(
            main,
            [
                "validate",
                "--service",
                "test-service",
                "--envs",
                "prod",
                "--output",
                "json",
                "--api-key",
                "test-key",
                "--app-key",
                "test-app",
            ],
        )

        assert result.exit_code == 0
        # JSON output should contain these fields
        assert '"service"' in result.output
        assert '"environments"' in result.output

    def test_validate_missing_api_keys(self, runner):
        """Test validate fails without API keys."""
        result = runner.invoke(
            main,
            ["validate", "--service", "test-service", "--envs", "prod"],
        )

        assert result.exit_code != 0
        assert "DD_API_KEY and DD_APP_KEY must be set" in result.output

    @patch("datadog_validator.cli.DatadogAPIClient")
    def test_validate_with_time_range(self, mock_client_class, runner):
        """Test validate with custom time range."""
        mock_client = MagicMock()
        mock_client.validate_service.return_value = {
            "runtime_metrics": FeatureCheckResult(True, "OK"),
        }
        mock_client_class.return_value = mock_client

        result = runner.invoke(
            main,
            [
                "validate",
                "--service",
                "test-service",
                "--envs",
                "prod",
                "--time-range",
                "24h",
                "--api-key",
                "test-key",
                "--app-key",
                "test-app",
            ],
        )

        assert result.exit_code == 0

    def test_validate_with_env_vars(self, runner):
        """Test validate uses environment variables for API keys."""
        with patch("datadog_validator.cli.DatadogAPIClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.validate_service.return_value = {
                "runtime_metrics": FeatureCheckResult(True, "OK"),
            }
            mock_client_class.return_value = mock_client

            result = runner.invoke(
                main,
                ["validate", "--service", "test-service", "--envs", "prod"],
                env={"DD_API_KEY": "env-api-key", "DD_APP_KEY": "env-app-key"},
            )

            assert result.exit_code == 0
            # Verify API client was created with env var keys
            mock_client_class.assert_called_once_with(api_key="env-api-key", app_key="env-app-key")


class TestCheckConfigCommand:
    """Tests for the check-config command."""

    @pytest.fixture
    def runner(self):
        """Create CLI test runner."""
        return CliRunner()

    @patch("datadog_validator.cli.validate_dockerfile")
    @patch("datadog_validator.cli.validate_helm")
    @patch("datadog_validator.cli.validate_dependencies")
    @patch("datadog_validator.cli.validate_service_inference")
    def test_check_config_basic(
        self, mock_service_inf, mock_deps, mock_helm, mock_dockerfile, runner, temp_service_dir
    ):
        """Test basic check-config command execution."""
        # Mock all validators to return success
        mock_dockerfile.return_value = {"dockerfile_check": FeatureCheckResult(True, "Dockerfile OK")}
        mock_helm.return_value = {"helm_check": FeatureCheckResult(True, "Helm OK")}
        mock_deps.return_value = {"deps_check": FeatureCheckResult(True, "Deps OK")}
        mock_service_inf.return_value = {"service_inf_check": FeatureCheckResult(True, "Service inf OK")}

        result = runner.invoke(
            main,
            ["check-config", "--service", "test-service", "--service-dir", temp_service_dir],
        )

        assert result.exit_code == 0
        assert "test-service" in result.output

        # Verify all validators were called
        mock_dockerfile.assert_called_once_with(temp_service_dir)
        mock_helm.assert_called_once_with(temp_service_dir)
        mock_deps.assert_called_once_with(temp_service_dir)
        mock_service_inf.assert_called_once_with(temp_service_dir)

    @patch("datadog_validator.cli.validate_dockerfile")
    @patch("datadog_validator.cli.validate_helm")
    @patch("datadog_validator.cli.validate_dependencies")
    @patch("datadog_validator.cli.validate_service_inference")
    def test_check_config_with_failures(
        self, mock_service_inf, mock_deps, mock_helm, mock_dockerfile, runner, temp_service_dir
    ):
        """Test check-config exits with error code when checks fail."""
        # Mock validators with some failures
        mock_dockerfile.return_value = {"dockerfile_check": FeatureCheckResult(False, "Dockerfile missing")}
        mock_helm.return_value = {"helm_check": FeatureCheckResult(True, "Helm OK")}
        mock_deps.return_value = {"deps_check": FeatureCheckResult(False, "Missing dependency")}
        mock_service_inf.return_value = {"service_inf_check": FeatureCheckResult(True, "Service inf OK")}

        result = runner.invoke(
            main,
            ["check-config", "--service", "test-service", "--service-dir", temp_service_dir],
        )

        # Should exit with error code 1 due to failures
        assert result.exit_code == 1

    @patch("datadog_validator.cli.validate_dockerfile")
    @patch("datadog_validator.cli.validate_helm")
    @patch("datadog_validator.cli.validate_dependencies")
    @patch("datadog_validator.cli.validate_service_inference")
    def test_check_config_json_output(
        self, mock_service_inf, mock_deps, mock_helm, mock_dockerfile, runner, temp_service_dir
    ):
        """Test check-config with JSON output format."""
        mock_dockerfile.return_value = {"dockerfile_check": FeatureCheckResult(True, "OK")}
        mock_helm.return_value = {"helm_check": FeatureCheckResult(True, "OK")}
        mock_deps.return_value = {"deps_check": FeatureCheckResult(True, "OK")}
        mock_service_inf.return_value = {"service_inf_check": FeatureCheckResult(True, "OK")}

        result = runner.invoke(
            main,
            ["check-config", "--service", "test-service", "--service-dir", temp_service_dir, "--output", "json"],
        )

        assert result.exit_code == 0
        # JSON output should be valid
        assert '"service"' in result.output
        assert '"environments"' in result.output
        assert '"local"' in result.output


class TestParseTimeRange:
    """Tests for _parse_time_range helper function."""

    def test_parse_hours(self):
        """Test parsing hours format."""
        assert _parse_time_range("1h") == 1
        assert _parse_time_range("6h") == 6
        assert _parse_time_range("24h") == 24

    def test_parse_days(self):
        """Test parsing days format."""
        assert _parse_time_range("1d") == 24
        assert _parse_time_range("7d") == 168

    def test_parse_no_unit(self):
        """Test parsing number without unit (assumes hours)."""
        assert _parse_time_range("1") == 1
        assert _parse_time_range("24") == 24

    def test_parse_case_insensitive(self):
        """Test parsing is case insensitive."""
        assert _parse_time_range("1H") == 1
        assert _parse_time_range("7D") == 168

    def test_parse_with_whitespace(self):
        """Test parsing handles whitespace."""
        assert _parse_time_range(" 1h ") == 1
        assert _parse_time_range(" 24h ") == 24

    def test_parse_invalid_format(self):
        """Test parsing raises error for invalid format."""
        from click import UsageError

        with pytest.raises(UsageError):
            _parse_time_range("invalid")

        with pytest.raises(UsageError):
            _parse_time_range("1x")


class TestMainCommand:
    """Tests for main CLI group."""

    @pytest.fixture
    def runner(self):
        """Create CLI test runner."""
        return CliRunner()

    def test_main_help(self, runner):
        """Test main command shows help."""
        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "Datadog telemetry configuration validator" in result.output

    def test_main_version(self, runner):
        """Test main command shows version."""
        result = runner.invoke(main, ["--version"])
        assert result.exit_code == 0

    def test_validate_help(self, runner):
        """Test validate subcommand shows help."""
        result = runner.invoke(main, ["validate", "--help"])
        assert result.exit_code == 0
        assert "Validate Datadog telemetry configuration" in result.output

    def test_check_config_help(self, runner):
        """Test check-config subcommand shows help."""
        result = runner.invoke(main, ["check-config", "--help"])
        assert result.exit_code == 0
        assert "Check local configuration files" in result.output
