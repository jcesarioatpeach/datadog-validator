"""Tests for Datadog API client."""

from unittest.mock import MagicMock, patch

import pytest

from datadog_validator.api_client import DatadogAPIClient, FeatureCheckResult


class TestDatadogAPIClient:
    """Tests for DatadogAPIClient class."""

    @pytest.fixture
    def api_client(self):
        """Create API client instance for testing."""
        return DatadogAPIClient(api_key="test_api_key", app_key="test_app_key")

    def test_init(self, api_client):
        """Test API client initialization."""
        assert api_client.configuration.api_key["apiKeyAuth"] == "test_api_key"
        assert api_client.configuration.api_key["appKeyAuth"] == "test_app_key"

    def test_get_time_range_default(self, api_client):
        """Test _get_time_range with default 1 hour."""
        from_time, to_time = api_client._get_time_range()

        # Should be 1 hour apart (in milliseconds)
        assert (to_time - from_time) == 3600000  # 1 hour in milliseconds
        assert from_time < to_time

    def test_get_time_range_custom_hours(self, api_client):
        """Test _get_time_range with custom hours."""
        from_time, to_time = api_client._get_time_range(hours=24)

        # Should be 24 hours apart
        assert (to_time - from_time) == 86400000  # 24 hours in milliseconds


class TestRuntimeMetrics:
    """Tests for runtime metrics check."""

    @pytest.fixture
    def api_client(self):
        """Create API client instance for testing."""
        return DatadogAPIClient(api_key="test_key", app_key="test_app")

    @patch("datadog_validator.api_client.ApiClient")
    def test_check_runtime_metrics_success(self, mock_api_client_class, api_client, mock_api_response_success):
        """Test runtime metrics check with metrics found."""
        # Setup mock
        mock_api_instance = MagicMock()
        mock_api_instance.query_timeseries_data.return_value = MagicMock(
            data=MagicMock(
                attributes=MagicMock(series=[{"metric": "runtime.python.cpu.percent", "points": [[1, 1.0]]}])
            )
        )
        mock_api_client = MagicMock()
        mock_api_client.__enter__.return_value = mock_api_client
        mock_api_client_class.return_value = mock_api_client

        with patch("datadog_validator.api_client.MetricsApi", return_value=mock_api_instance):
            result = api_client.check_runtime_metrics("test-service", "prod")

        assert result.enabled is True
        assert "runtime metrics" in result.details
        assert result.last_seen is not None
        assert result.metrics_found is not None
        assert len(result.metrics_found) > 0

    @patch("datadog_validator.api_client.ApiClient")
    def test_check_runtime_metrics_none_found(self, mock_api_client_class, api_client, mock_api_response_empty):
        """Test runtime metrics check with no metrics found."""
        mock_api_instance = MagicMock()
        mock_api_instance.query_timeseries_data.return_value = MagicMock(
            data=MagicMock(attributes=MagicMock(series=[]))
        )
        mock_api_client = MagicMock()
        mock_api_client.__enter__.return_value = mock_api_client
        mock_api_client_class.return_value = mock_api_client

        with patch("datadog_validator.api_client.MetricsApi", return_value=mock_api_instance):
            result = api_client.check_runtime_metrics("test-service", "prod")

        assert result.enabled is False
        assert "No runtime metrics found" in result.details

    @patch("datadog_validator.api_client.ApiClient")
    def test_check_runtime_metrics_api_error(self, mock_api_client_class, api_client):
        """Test runtime metrics check with API error."""
        mock_api_client = MagicMock()
        mock_api_client.__enter__.side_effect = Exception("API connection failed")
        mock_api_client_class.return_value = mock_api_client

        result = api_client.check_runtime_metrics("test-service", "prod")

        assert result.enabled is False
        assert "Error" in result.details
        assert result.error is not None


class TestLogCorrelation:
    """Tests for log correlation check."""

    @pytest.fixture
    def api_client(self):
        """Create API client instance for testing."""
        return DatadogAPIClient(api_key="test_key", app_key="test_app")

    @patch("datadog_validator.api_client.ApiClient")
    def test_check_log_correlation_success(self, mock_api_client_class, api_client, mock_logs_response_success):
        """Test log correlation check with correlated logs found."""
        mock_api_instance = MagicMock()
        mock_api_instance.list_logs.return_value = MagicMock(data=[{"id": "log1", "attributes": {}}])
        mock_api_client = MagicMock()
        mock_api_client.__enter__.return_value = mock_api_client
        mock_api_client_class.return_value = mock_api_client

        with patch("datadog_validator.api_client.LogsApi", return_value=mock_api_instance):
            result = api_client.check_log_correlation("test-service", "prod")

        assert result.enabled is True
        assert "trace correlation" in result.details
        assert result.last_seen is not None

    @patch("datadog_validator.api_client.ApiClient")
    def test_check_log_correlation_none_found(self, mock_api_client_class, api_client):
        """Test log correlation check with no correlated logs."""
        mock_api_instance = MagicMock()
        mock_api_instance.list_logs.return_value = MagicMock(data=[])
        mock_api_client = MagicMock()
        mock_api_client.__enter__.return_value = mock_api_client
        mock_api_client_class.return_value = mock_api_client

        with patch("datadog_validator.api_client.LogsApi", return_value=mock_api_instance):
            result = api_client.check_log_correlation("test-service", "prod")

        assert result.enabled is False
        assert "No logs with trace correlation found" in result.details

    @patch("datadog_validator.api_client.ApiClient")
    def test_check_log_correlation_api_error(self, mock_api_client_class, api_client):
        """Test log correlation check with API error."""
        mock_api_client = MagicMock()
        mock_api_client.__enter__.side_effect = Exception("Logs API error")
        mock_api_client_class.return_value = mock_api_client

        result = api_client.check_log_correlation("test-service", "prod")

        assert result.enabled is False
        assert "Error" in result.details
        assert result.error is not None


class TestDistributedTracing:
    """Tests for distributed tracing check."""

    @pytest.fixture
    def api_client(self):
        """Create API client instance for testing."""
        return DatadogAPIClient(api_key="test_key", app_key="test_app")

    @patch("datadog_validator.api_client.ApiClient")
    def test_check_distributed_tracing_success(self, mock_api_client_class, api_client):
        """Test distributed tracing check with trace data found."""
        mock_api_instance = MagicMock()
        mock_api_instance.query_timeseries_data.return_value = MagicMock(
            data=MagicMock(attributes=MagicMock(series=[{"metric": "trace.flask.request.hits", "points": [[1, 5.0]]}]))
        )
        mock_api_client = MagicMock()
        mock_api_client.__enter__.return_value = mock_api_client
        mock_api_client_class.return_value = mock_api_client

        with patch("datadog_validator.api_client.MetricsApi", return_value=mock_api_instance):
            result = api_client.check_distributed_tracing("test-service", "prod")

        assert result.enabled is True
        assert "trace data" in result.details
        assert result.last_seen is not None

    @patch("datadog_validator.api_client.ApiClient")
    def test_check_distributed_tracing_none_found(self, mock_api_client_class, api_client):
        """Test distributed tracing check with no trace data."""
        mock_api_instance = MagicMock()
        mock_api_instance.query_timeseries_data.return_value = MagicMock(
            data=MagicMock(attributes=MagicMock(series=[]))
        )
        mock_api_client = MagicMock()
        mock_api_client.__enter__.return_value = mock_api_client
        mock_api_client_class.return_value = mock_api_client

        with patch("datadog_validator.api_client.MetricsApi", return_value=mock_api_instance):
            result = api_client.check_distributed_tracing("test-service", "prod")

        assert result.enabled is False
        assert "No trace data found" in result.details


class TestErrorTracking:
    """Tests for error tracking check."""

    @pytest.fixture
    def api_client(self):
        """Create API client instance for testing."""
        return DatadogAPIClient(api_key="test_key", app_key="test_app")

    @patch("datadog_validator.api_client.ApiClient")
    def test_check_error_tracking_success(self, mock_api_client_class, api_client):
        """Test error tracking check with error metrics found."""
        mock_api_instance = MagicMock()
        mock_api_instance.query_timeseries_data.return_value = MagicMock(
            data=MagicMock(
                attributes=MagicMock(series=[{"metric": "trace.flask.request.errors", "points": [[1, 2.0]]}])
            )
        )
        mock_api_client = MagicMock()
        mock_api_client.__enter__.return_value = mock_api_client
        mock_api_client_class.return_value = mock_api_client

        with patch("datadog_validator.api_client.MetricsApi", return_value=mock_api_instance):
            result = api_client.check_error_tracking("test-service", "prod")

        assert result.enabled is True
        assert "Error tracking" in result.details
        assert result.last_seen is not None


class TestInfrastructureMonitoring:
    """Tests for infrastructure monitoring check."""

    @pytest.fixture
    def api_client(self):
        """Create API client instance for testing."""
        return DatadogAPIClient(api_key="test_key", app_key="test_app")

    @patch("datadog_validator.api_client.ApiClient")
    def test_check_infrastructure_monitoring_success(self, mock_api_client_class, api_client):
        """Test infrastructure monitoring check with system metrics found."""
        mock_api_instance = MagicMock()
        mock_api_instance.query_timeseries_data.return_value = MagicMock(
            data=MagicMock(attributes=MagicMock(series=[{"metric": "system.cpu.user", "points": [[1, 50.0]]}]))
        )
        mock_api_client = MagicMock()
        mock_api_client.__enter__.return_value = mock_api_client
        mock_api_client_class.return_value = mock_api_client

        with patch("datadog_validator.api_client.MetricsApi", return_value=mock_api_instance):
            result = api_client.check_infrastructure_monitoring("test-service", "prod")

        assert result.enabled is True
        assert "system metrics" in result.details
        assert result.metrics_found is not None
        assert len(result.metrics_found) > 0


class TestLogManagement:
    """Tests for log management check."""

    @pytest.fixture
    def api_client(self):
        """Create API client instance for testing."""
        return DatadogAPIClient(api_key="test_key", app_key="test_app")

    @patch("datadog_validator.api_client.ApiClient")
    def test_check_log_management_success(self, mock_api_client_class, api_client):
        """Test log management check with logs found."""
        mock_api_instance = MagicMock()
        mock_api_instance.list_logs.return_value = MagicMock(data=[{"id": "log1"}])
        mock_api_client = MagicMock()
        mock_api_client.__enter__.return_value = mock_api_client
        mock_api_client_class.return_value = mock_api_client

        with patch("datadog_validator.api_client.LogsApi", return_value=mock_api_instance):
            result = api_client.check_log_management("test-service", "prod")

        assert result.enabled is True
        assert "Logs are being collected" in result.details
        assert result.last_seen is not None


class TestVersionTagging:
    """Tests for version tagging check."""

    @pytest.fixture
    def api_client(self):
        """Create API client instance for testing."""
        return DatadogAPIClient(api_key="test_key", app_key="test_app")

    @patch("datadog_validator.api_client.ApiClient")
    def test_check_version_tagging_in_service_def(self, mock_api_client_class, api_client):
        """Test version tagging found in service definition."""
        mock_api_instance = MagicMock()
        mock_response = MagicMock()
        mock_response.data = MagicMock()
        mock_response.data.attributes = MagicMock()
        mock_response.data.attributes.tags = ["version:1.2.3"]
        mock_api_instance.get_service_definition.return_value = mock_response

        mock_api_client = MagicMock()
        mock_api_client.__enter__.return_value = mock_api_client
        mock_api_client_class.return_value = mock_api_client

        with patch("datadog_validator.api_client.ServiceDefinitionApi", return_value=mock_api_instance):
            result = api_client.check_version_tagging("test-service", "prod")

        assert result.enabled is True
        assert "1.2.3" in result.details

    @patch("datadog_validator.api_client.ApiClient")
    def test_check_version_tagging_none_found(self, mock_api_client_class, api_client):
        """Test version tagging check with no version tag."""
        mock_svc_api = MagicMock()
        mock_svc_api.get_service_definition.side_effect = Exception("Not found")

        mock_metrics_api = MagicMock()
        mock_metrics_api.query_timeseries_data.return_value = MagicMock(data=MagicMock(attributes=MagicMock(series=[])))

        mock_api_client = MagicMock()
        mock_api_client.__enter__.return_value = mock_api_client
        mock_api_client_class.return_value = mock_api_client

        with (
            patch("datadog_validator.api_client.ServiceDefinitionApi", return_value=mock_svc_api),
            patch("datadog_validator.api_client.MetricsApi", return_value=mock_metrics_api),
        ):
            result = api_client.check_version_tagging("test-service", "prod")

        assert result.enabled is False
        assert "No version tag found" in result.details


class TestValidateService:
    """Tests for the main validate_service method."""

    @pytest.fixture
    def api_client(self):
        """Create API client instance for testing."""
        return DatadogAPIClient(api_key="test_key", app_key="test_app")

    def test_validate_service_structure(self, api_client):
        """Test that validate_service returns all expected checks."""
        # Mock all the individual check methods
        with (
            patch.object(api_client, "check_runtime_metrics", return_value=FeatureCheckResult(True, "Test")),
            patch.object(api_client, "check_log_correlation", return_value=FeatureCheckResult(True, "Test")),
            patch.object(api_client, "check_distributed_tracing", return_value=FeatureCheckResult(True, "Test")),
            patch.object(api_client, "check_error_tracking", return_value=FeatureCheckResult(True, "Test")),
            patch.object(api_client, "check_infrastructure_monitoring", return_value=FeatureCheckResult(True, "Test")),
            patch.object(api_client, "check_log_management", return_value=FeatureCheckResult(True, "Test")),
            patch.object(api_client, "check_version_tagging", return_value=FeatureCheckResult(True, "Test")),
            patch.object(api_client, "check_git_metadata", return_value=FeatureCheckResult(True, "Test")),
        ):
            results = api_client.validate_service("test-service", "prod")

        # Verify all expected keys are present
        expected_keys = {
            "runtime_metrics",
            "log_correlation",
            "distributed_tracing",
            "error_tracking",
            "infrastructure_monitoring",
            "log_management",
            "version_tagging",
            "link_source_code",
            "live_debugger",
            "dynamic_instrumentation",
        }

        assert set(results.keys()) == expected_keys
        assert all(isinstance(v, FeatureCheckResult) for v in results.values())

    def test_validate_service_calls_all_checks(self, api_client):
        """Test that validate_service calls all individual check methods."""
        # Mock all individual check methods to return specific results
        with (
            patch.object(
                api_client, "check_runtime_metrics", return_value=FeatureCheckResult(True, "Runtime metrics OK")
            ),
            patch.object(
                api_client, "check_log_correlation", return_value=FeatureCheckResult(True, "Log correlation OK")
            ),
            patch.object(api_client, "check_distributed_tracing", return_value=FeatureCheckResult(True, "Tracing OK")),
            patch.object(
                api_client, "check_error_tracking", return_value=FeatureCheckResult(True, "Error tracking OK")
            ),
            patch.object(
                api_client,
                "check_infrastructure_monitoring",
                return_value=FeatureCheckResult(True, "Infrastructure OK"),
            ),
            patch.object(api_client, "check_log_management", return_value=FeatureCheckResult(True, "Logs OK")),
            patch.object(api_client, "check_version_tagging", return_value=FeatureCheckResult(True, "Versioning OK")),
            patch.object(api_client, "check_git_metadata", return_value=FeatureCheckResult(True, "Git metadata OK")),
        ):
            results = api_client.validate_service("test-service", "prod")

        # Verify results contain expected data
        assert results["runtime_metrics"].details == "Runtime metrics OK"
        assert results["log_correlation"].details == "Log correlation OK"
