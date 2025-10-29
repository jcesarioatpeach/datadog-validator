"""Tests for dependencies validator."""

import tempfile
from pathlib import Path

from datadog_validator.validators.dependencies import validate_dependencies


class TestDependenciesValidator:
    """Tests for dependencies validation."""

    def test_good_pipfile(self):
        """Test validation of a Pipfile with good ddtrace version."""
        with tempfile.TemporaryDirectory() as tmpdir:
            pipfile_path = Path(tmpdir) / "Pipfile"
            pipfile_path.write_text("""
[[source]]
url = "https://pypi.org/simple"
verify_ssl = true
name = "pypi"

[packages]
flask = "==3.0.0"
ddtrace = "==3.16.1"

[requires]
python_version = "3.11"
            """)

            results = validate_dependencies(tmpdir)

            assert results["ddtrace_version"].enabled is True
            assert "3.16.1" in results["ddtrace_version"].details
            assert "good version" in results["ddtrace_version"].details

    def test_old_ddtrace_version(self):
        """Test detection of old ddtrace version."""
        with tempfile.TemporaryDirectory() as tmpdir:
            pipfile_path = Path(tmpdir) / "Pipfile"
            pipfile_path.write_text("""
[packages]
ddtrace = "==1.5.0"
            """)

            results = validate_dependencies(tmpdir)

            assert results["ddtrace_version"].enabled is False
            assert "1.5.0" in results["ddtrace_version"].details
            assert "consider upgrading" in results["ddtrace_version"].details

    def test_requirements_txt(self):
        """Test validation of requirements.txt."""
        with tempfile.TemporaryDirectory() as tmpdir:
            requirements_path = Path(tmpdir) / "requirements.txt"
            requirements_path.write_text("""
flask==3.0.0
ddtrace==2.10.0
redis==5.0.0
            """)

            results = validate_dependencies(tmpdir)

            assert results["ddtrace_version"].enabled is True
            assert "2.10.0" in results["ddtrace_version"].details

    def test_pyproject_toml(self):
        """Test validation of pyproject.toml."""
        with tempfile.TemporaryDirectory() as tmpdir:
            pyproject_path = Path(tmpdir) / "pyproject.toml"
            pyproject_path.write_text("""
[project]
name = "my-service"
dependencies = [
    "flask>=3.0.0",
    "ddtrace==2.5.0",
]
            """)

            results = validate_dependencies(tmpdir)

            assert results["ddtrace_version"].enabled is True
            assert "2.5.0" in results["ddtrace_version"].details

    def test_missing_ddtrace(self):
        """Test detection of missing ddtrace."""
        with tempfile.TemporaryDirectory() as tmpdir:
            pipfile_path = Path(tmpdir) / "Pipfile"
            pipfile_path.write_text("""
[packages]
flask = "==3.0.0"
            """)

            results = validate_dependencies(tmpdir)

            assert results["ddtrace_version"].enabled is False
            assert "ddtrace not found" in results["ddtrace_version"].details

    def test_missing_dependency_file(self):
        """Test handling of missing dependency file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = validate_dependencies(tmpdir)

            assert results["dependencies_exist"].enabled is False
            assert "No dependency file found" in results["dependencies_exist"].details

    def test_version_edge_cases(self):
        """Test version parsing edge cases."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Test version 1.20.0 (should pass)
            pipfile_path = Path(tmpdir) / "Pipfile"
            pipfile_path.write_text("""
[packages]
ddtrace = "==1.20.0"
            """)

            results = validate_dependencies(tmpdir)
            assert results["ddtrace_version"].enabled is True

        with tempfile.TemporaryDirectory() as tmpdir:
            # Test version 1.19.0 (should fail)
            pipfile_path = Path(tmpdir) / "Pipfile"
            pipfile_path.write_text("""
[packages]
ddtrace = "==1.19.0"
            """)

            results = validate_dependencies(tmpdir)
            assert results["ddtrace_version"].enabled is False

    def test_go_v2_latest(self):
        """Test validation of Go service with latest v2 dd-trace-go."""
        with tempfile.TemporaryDirectory() as tmpdir:
            go_mod_path = Path(tmpdir) / "go.mod"
            go_mod_path.write_text("""
module github.com/example/webhooks

go 1.21

require (
    github.com/DataDog/dd-trace-go/v2 v2.15.0
    github.com/redis/go-redis/v9 v9.0.5
)
            """)

            results = validate_dependencies(tmpdir)

            assert results["dd_trace_go_version"].enabled is True
            assert "2.15.0" in results["dd_trace_go_version"].details
            assert "latest major version v2" in results["dd_trace_go_version"].details

    def test_go_v1_old_major_version(self):
        """Test detection of old major version v1 dd-trace-go."""
        with tempfile.TemporaryDirectory() as tmpdir:
            go_mod_path = Path(tmpdir) / "go.mod"
            go_mod_path.write_text("""
module github.com/example/webhooks

go 1.21

require (
    gopkg.in/DataDog/dd-trace-go.v1 v1.69.1
    github.com/redis/go-redis/v9 v9.0.5
)
            """)

            results = validate_dependencies(tmpdir)

            assert results["dd_trace_go_version"].enabled is False
            assert "1.69.1" in results["dd_trace_go_version"].details
            assert "old major version v1" in results["dd_trace_go_version"].details
            assert "Upgrade to v2" in results["dd_trace_go_version"].details
            assert "MIGRATING.md" in results["dd_trace_go_version"].details

    def test_go_missing_dd_trace(self):
        """Test detection of missing dd-trace-go in Go service."""
        with tempfile.TemporaryDirectory() as tmpdir:
            go_mod_path = Path(tmpdir) / "go.mod"
            go_mod_path.write_text("""
module github.com/example/service

go 1.21

require (
    github.com/redis/go-redis/v9 v9.0.5
)
            """)

            results = validate_dependencies(tmpdir)

            assert results["dd_trace_go_version"].enabled is False
            assert "dd-trace-go not found" in results["dd_trace_go_version"].details
