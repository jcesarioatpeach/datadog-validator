# AI Assistant Guidance for Datadog Validator

This file provides guidance to AI assistants when working with code in this repository.

---

## Project Overview

**Datadog Validator** is a pure-code validation tool for auditing Datadog telemetry configuration and verifying feature enablement across Python services. It queries the Datadog API to verify telemetry is actually working, not just configured.

## Core Principles

### 1. Pure Code, No AI Enhancement
This is a reliability-focused tool. Users need deterministic, trustworthy validation results. No LLM-based analysis or synthesis.

### 2. Two-Layer Validation
1. **Local Config Checks**: Scan service files (Dockerfile, Helm charts, dependencies) for proper Datadog setup
2. **API Verification**: Query Datadog API to verify telemetry features are actually working

### 3. Dual Output Modes
- **Terminal**: Human-readable output with colors and formatting
- **JSON**: Machine-readable output for automation and CI/CD integration

## Architecture

```
datadog-validator/
├── src/datadog_validator/
│   ├── api_client.py          # Datadog API client with feature checks
│   ├── cli.py                 # Click CLI interface
│   ├── output/
│   │   ├── json_formatter.py      # JSON output formatter
│   │   └── terminal_formatter.py  # Terminal output formatter
│   └── validators/
│       ├── dockerfile.py          # Dockerfile validation
│       ├── helm.py                # Helm chart validation
│       ├── dependencies.py        # ddtrace version checks
│       └── service_inference.py   # Service mapping checks
└── tests/
    └── ...
```

## Development Guidelines

### Code Style
- Python 3.11+ with type hints
- Line length: 120 characters
- Use `ruff` for linting and formatting
- Follow PEP 8 conventions

### Testing
```bash
# Run tests
pytest

# Run with coverage
pytest --cov=datadog_validator --cov-report=html
```

### Dependencies
- Use standard library when possible
- Core dependencies:
  - `datadog-api-client>=2.0.0` - Official Datadog API client
  - `click>=8.0.0` - CLI framework
  - `pyyaml>=6.0.0` - YAML parsing for Helm charts
  - `python-dateutil>=2.8.0` - Date handling

### API Query Strategy

**Time Range**: Last 1 hour (configurable)
- Balances freshness with API rate limits
- User can override with `--time-range` flag

**Feature Detection**: Check for data presence, not feature flags
- Runtime Metrics: Query for `runtime.python.*` metrics
- Log Correlation: Query logs for `dd.trace_id` field
- Distributed Tracing: Query for `trace.*.request.hits` metrics
- Error Tracking: Query for `trace.*.request.errors` metrics

## Telemetry Features Checked

### Via API
1. **Runtime Metrics** - `runtime.python.*` metrics
2. **Log Correlation** - Logs with `dd.trace_id` field
3. **Distributed Tracing** - Trace/span data
4. **Error Tracking** - Error spans/traces
5. **Infrastructure Monitoring** - System metrics (`system.cpu.*`, `docker.*`)
6. **Log Management** - Service logs
7. **Version Tagging** - Version tag in metrics/service definition
8. **Link Source Code** - Git metadata in traces

### Via Local Config
9. **Live Debugger** - `DD_DYNAMIC_INSTRUMENTATION_ENABLED` env var
10. **Dynamic Instrumentation** - Config in deployment files
11. **Service Inference** - No deprecated `DD_SERVICE_MAPPING`

## Common Tasks

### Adding a New Feature Check

1. Add method to `DatadogAPIClient` in `api_client.py`
2. Return `FeatureCheckResult` with:
   - `enabled`: bool
   - `details`: descriptive message
   - `last_seen`: optional datetime
   - `metrics_found`: optional list of metrics
   - `error`: optional error message
3. Update `validate_service()` to call your new check
4. Add test in `tests/test_api_client.py`

### Adding a Local Config Validator

1. Create new file in `validators/`
2. Implement validator function that:
   - Takes service directory path as input
   - Returns `FeatureCheckResult`
   - Checks specific config files (Dockerfile, Helm, etc.)
3. Update CLI to call your validator

### Updating Output Formatters

- **JSON**: Edit `output/json_formatter.py`
- **Terminal**: Edit `output/terminal_formatter.py`
- Maintain consistency: both should show same information, just different formats

## Error Handling

### API Errors
- Catch and log specific exceptions
- Return `FeatureCheckResult` with `error` field populated
- Don't crash the entire validation - continue checking other features

### Missing Configuration
- Return `enabled=False` with descriptive `details`
- Explain what's missing and how to fix it

### Rate Limiting
- Use 1-hour time range to minimize API calls
- Consider implementing caching for rapid re-runs (future enhancement)

## Testing Strategy

### Unit Tests
- Mock Datadog API responses
- Test each feature check independently
- Test error handling paths

### Integration Tests
- Use real Datadog API (with test account)
- Verify end-to-end validation flows
- Test against known-good and known-bad configurations

### Example Test Structure
```python
def test_runtime_metrics_enabled():
    """Test runtime metrics detection when metrics are present."""
    client = DatadogAPIClient(api_key="test", app_key="test")
    # Mock API response with runtime metrics
    result = client.check_runtime_metrics("test-service", "dev")
    assert result.enabled is True
    assert "runtime.python" in result.details
```

## Usage Examples

### Basic Validation
```bash
# Validate communicator service in dev, sandbox, prod
datadog-validator validate --service communicator --envs dev,sandbox,prod

# JSON output for automation
datadog-validator validate --service communicator --envs dev,sandbox,prod --output json
```

### Local Config Check Only
```bash
datadog-validator check-config --service communicator --service-dir ./communicator
```

### With Custom Time Range
```bash
datadog-validator validate --service communicator --envs dev --time-range 24h
```

## CI/CD Integration

The JSON output is designed for CI/CD integration:

```yaml
# Example GitHub Actions workflow
- name: Validate Datadog Configuration
  run: |
    datadog-validator validate \
      --service ${{ matrix.service }} \
      --envs prod \
      --output json > validation.json
    
- name: Check Results
  run: |
    # Parse JSON and fail if pass rate < 90%
    python scripts/check_validation.py validation.json
```

## Git Commit Message Guidelines

When creating git commits:

```
<type>: <subject>

<body>
```

Types: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`

## Future Enhancements

Potential improvements (not implemented yet):
1. **Caching**: Cache API results for rapid re-runs
2. **Historical Tracking**: Store validation results over time
3. **Alerting**: Send notifications when validation fails
4. **Auto-Fix**: Suggest or apply configuration fixes
5. **Multi-Language Support**: Extend beyond Python (Go, Node.js, etc.)

## Questions?

This is a straightforward pure-code project. If you have questions:
1. Check the README.md for usage examples
2. Look at existing code in `api_client.py` for patterns
3. Review tests for expected behavior

## Remember

- **Reliability over features**: Users depend on accurate validation
- **Clear error messages**: Help users fix issues, don't just report them
- **Test thoroughly**: Mock API responses, test error paths
- **Keep it simple**: This is pure code, no complex abstractions needed
