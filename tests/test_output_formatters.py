"""Tests for output formatters."""

import json
from datetime import datetime

from datadog_validator.output import format_json, format_terminal


class TestTerminalFormatter:
    """Tests for terminal output formatter."""

    def test_format_terminal_all_pass(self, all_pass_results):
        """Test terminal formatting with all checks passing."""
        environments = {"prod": all_pass_results}
        output = format_terminal("test-service", environments)

        assert "test-service" in output
        assert "Environment: prod" in output
        assert "✓" in output
        assert "ENABLED" in output
        assert "Pass Rate: 100.0%" in output
        assert "Passed: 3" in output
        assert "Failed: 0" in output

    def test_format_terminal_all_fail(self, all_fail_results):
        """Test terminal formatting with all checks failing."""
        environments = {"prod": all_fail_results}
        output = format_terminal("test-service", environments)

        assert "test-service" in output
        assert "Environment: prod" in output
        assert "⚠" in output or "✗" in output  # Warning or failed symbols
        assert "DISABLED" in output
        assert "Pass Rate: 0.0%" in output
        assert "Passed: 0" in output
        assert "Warnings: 3" in output  # All have errors, so warnings

    def test_format_terminal_mixed_results(self, sample_results):
        """Test terminal formatting with mixed pass/fail results."""
        environments = {"staging": sample_results}
        output = format_terminal("mixed-service", environments)

        assert "mixed-service" in output
        assert "Environment: staging" in output
        assert "✓" in output  # Some passing
        assert "⚠" in output  # Some with errors
        assert "Total Checks: 3" in output
        assert "Passed: 2" in output
        assert "Warnings: 1" in output

    def test_format_terminal_empty_results(self, empty_results):
        """Test terminal formatting with no results."""
        environments = {"dev": empty_results}
        output = format_terminal("empty-service", environments)

        assert "empty-service" in output
        assert "Environment: dev" in output
        assert "Total Checks: 0" in output
        assert "Passed: 0" in output
        assert "Pass Rate: 0.0%" in output

    def test_format_terminal_multiple_environments(self, all_pass_results, all_fail_results):
        """Test terminal formatting with multiple environments."""
        environments = {"prod": all_pass_results, "dev": all_fail_results}
        output = format_terminal("multi-env-service", environments)

        assert "multi-env-service" in output
        assert "Environment: prod" in output
        assert "Environment: dev" in output
        assert "Total Checks: 6" in output  # 3 from each env

    def test_format_terminal_with_datetime(self, feature_check_success):
        """Test terminal formatting with last_seen datetime."""
        result = feature_check_success("Check passed", last_seen=datetime(2025, 1, 29, 14, 30, 0))
        environments = {"prod": {"check_with_time": result}}
        output = format_terminal("time-service", environments)

        assert "Last Seen: 2025-01-29 14:30:00" in output

    def test_format_terminal_with_metrics(self, feature_check_success):
        """Test terminal formatting with metrics found."""
        result = feature_check_success("Metrics flowing", metrics_found=["runtime.python.cpu", "runtime.python.mem"])
        environments = {"prod": {"runtime_metrics": result}}
        output = format_terminal("metrics-service", environments)

        assert "Metrics: runtime.python.cpu, runtime.python.mem" in output

    def test_format_terminal_with_error(self, feature_check_failure):
        """Test terminal formatting with error message."""
        result = feature_check_failure("Check failed", error="Configuration missing: DD_API_KEY")
        environments = {"prod": {"error_check": result}}
        output = format_terminal("error-service", environments)

        assert "Error: Configuration missing: DD_API_KEY" in output
        assert "⚠" in output  # Error shows warning symbol

    def test_format_terminal_feature_name_formatting(self, feature_check_success):
        """Test that feature names are properly formatted (underscores to spaces, title case)."""
        result = feature_check_success("Test check")
        environments = {"prod": {"runtime_metrics_enabled": result}}
        output = format_terminal("format-test", environments)

        assert "Runtime Metrics Enabled" in output  # Underscore replaced, title case


class TestJSONFormatter:
    """Tests for JSON output formatter."""

    def test_format_json_all_pass(self, all_pass_results):
        """Test JSON formatting with all checks passing."""
        environments = {"prod": all_pass_results}
        output = format_json("test-service", environments)

        # Verify valid JSON
        data = json.loads(output)

        assert data["service"] == "test-service"
        assert "timestamp" in data
        assert "prod" in data["environments"]
        assert len(data["environments"]["prod"]) == 3
        assert data["summary"]["total_checks"] == 3
        assert data["summary"]["passed"] == 3
        assert data["summary"]["failed"] == 0
        assert data["summary"]["warnings"] == 0

    def test_format_json_all_fail(self, all_fail_results):
        """Test JSON formatting with all checks failing."""
        environments = {"prod": all_fail_results}
        output = format_json("test-service", environments)

        data = json.loads(output)

        assert data["service"] == "test-service"
        assert data["summary"]["total_checks"] == 3
        assert data["summary"]["passed"] == 0
        assert data["summary"]["warnings"] == 3  # All have errors

    def test_format_json_mixed_results(self, sample_results):
        """Test JSON formatting with mixed pass/fail results."""
        environments = {"staging": sample_results}
        output = format_json("mixed-service", environments)

        data = json.loads(output)

        assert data["service"] == "mixed-service"
        assert "staging" in data["environments"]
        assert data["summary"]["total_checks"] == 3
        assert data["summary"]["passed"] == 2
        assert data["summary"]["warnings"] == 1

    def test_format_json_empty_results(self, empty_results):
        """Test JSON formatting with no results."""
        environments = {"dev": empty_results}
        output = format_json("empty-service", environments)

        data = json.loads(output)

        assert data["service"] == "empty-service"
        assert "dev" in data["environments"]
        assert len(data["environments"]["dev"]) == 0
        assert data["summary"]["total_checks"] == 0

    def test_format_json_structure(self, sample_results):
        """Test JSON output has expected structure."""
        environments = {"prod": sample_results}
        output = format_json("struct-test", environments)

        data = json.loads(output)

        # Top-level keys
        assert "service" in data
        assert "timestamp" in data
        assert "environments" in data
        assert "summary" in data

        # Summary keys
        assert "total_checks" in data["summary"]
        assert "passed" in data["summary"]
        assert "failed" in data["summary"]
        assert "warnings" in data["summary"]

        # Environment result keys
        for check_result in data["environments"]["prod"].values():
            assert "enabled" in check_result
            assert "details" in check_result
            assert "last_seen" in check_result

    def test_format_json_datetime_serialization(self, feature_check_success):
        """Test that datetime objects are properly serialized to ISO format."""
        result = feature_check_success("Check passed", last_seen=datetime(2025, 1, 29, 14, 30, 0))
        environments = {"prod": {"check_with_time": result}}
        output = format_json("time-service", environments)

        data = json.loads(output)

        # Check datetime is ISO format string
        last_seen = data["environments"]["prod"]["check_with_time"]["last_seen"]
        assert isinstance(last_seen, str)
        assert last_seen.startswith("2025-01-29T14:30:00")

    def test_format_json_with_metrics(self, feature_check_success):
        """Test JSON formatting includes metrics_found when present."""
        result = feature_check_success("Metrics flowing", metrics_found=["runtime.python.cpu", "runtime.python.mem"])
        environments = {"prod": {"runtime_metrics": result}}
        output = format_json("metrics-service", environments)

        data = json.loads(output)

        check_data = data["environments"]["prod"]["runtime_metrics"]
        assert "metrics_found" in check_data
        assert len(check_data["metrics_found"]) == 2
        assert "runtime.python.cpu" in check_data["metrics_found"]

    def test_format_json_with_error(self, feature_check_failure):
        """Test JSON formatting includes error when present."""
        result = feature_check_failure("Check failed", error="Configuration missing")
        environments = {"prod": {"error_check": result}}
        output = format_json("error-service", environments)

        data = json.loads(output)

        check_data = data["environments"]["prod"]["error_check"]
        assert "error" in check_data
        assert check_data["error"] == "Configuration missing"

    def test_format_json_multiple_environments(self, all_pass_results, all_fail_results):
        """Test JSON formatting with multiple environments."""
        environments = {"prod": all_pass_results, "dev": all_fail_results}
        output = format_json("multi-env", environments)

        data = json.loads(output)

        assert "prod" in data["environments"]
        assert "dev" in data["environments"]
        assert len(data["environments"]["prod"]) == 3
        assert len(data["environments"]["dev"]) == 3
        assert data["summary"]["total_checks"] == 6

    def test_format_json_parseability(self, sample_results):
        """Test that output is valid, parseable JSON."""
        environments = {"prod": sample_results}
        output = format_json("parse-test", environments)

        # Should not raise exception
        data = json.loads(output)

        # Should be a dictionary
        assert isinstance(data, dict)

        # Should be re-serializable
        re_serialized = json.dumps(data)
        assert isinstance(re_serialized, str)

    def test_format_json_indent(self, all_pass_results):
        """Test that JSON output is indented (human-readable)."""
        environments = {"prod": all_pass_results}
        output = format_json("indent-test", environments)

        # Indented JSON has newlines
        assert "\n" in output
        # Indented JSON has spaces for indentation
        assert "  " in output
