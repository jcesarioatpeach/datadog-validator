# Datadog Validator

A pure-code validation tool for auditing Datadog telemetry configuration and verifying feature enablement across Python services.

## Features

- **Local Configuration Validation**: Scans Dockerfile, Helm charts, and dependency files
- **Datadog API Verification**: Queries Datadog API to verify telemetry features are working
- **Multi-Environment Support**: Check dev, sandbox, prod, or any custom environments
- **Dual Output**: Terminal (human-readable) and JSON (machine-readable for automation)

## Telemetry Features Checked

- Link Source Code
- Version Tagging
- Runtime Metrics
- Error Tracking
- Logs Correlation
- Live Debugger (Python)
- Dynamic Instrumentation (Python)
- Distributed Tracing
- Infrastructure Monitoring
- Log Management
- Service Inference (modern vs deprecated patterns)

## Installation

```bash
# Using uv (recommended)
uv pip install -e .

# Or using pip
pip install -e .
```

## Configuration

Set your Datadog API and App keys as environment variables:

```bash
export DD_API_KEY="your-api-key"
export DD_APP_KEY="your-app-key"
```

## Usage

### Validate a service

```bash
# Terminal output
datadog-validator validate --service communicator --envs dev,sandbox,prod

# JSON output
datadog-validator validate --service communicator --envs dev,sandbox,prod --output json
```

### Check local configuration only

```bash
datadog-validator check-config --service communicator --service-dir ./communicator
```

## Development

```bash
# Install with dev dependencies
uv pip install -e ".[dev]"

# Run tests
pytest

# Run linting
ruff check .

# Format code
ruff format .
```

## Architecture

- **Pure Code**: No AI enhancement needed, just reliable validation
- **Two-Layer Validation**:
  1. Local config checks (is it configured to send data?)
  2. API verification (is Datadog actually receiving the data?)
- **Modular Design**: Each validator is independent and testable

## Project Structure

```
datadog-validator/
├── src/
│   └── datadog_validator/
│       ├── __init__.py
│       ├── cli.py              # Click CLI interface
│       ├── api_client.py       # Datadog API client
│       ├── validators/
│       │   ├── __init__.py
│       │   ├── api_validator.py      # API-based checks
│       │   ├── dockerfile.py          # Dockerfile validation
│       │   ├── helm.py                # Helm chart validation
│       │   ├── dependencies.py        # ddtrace version checks
│       │   └── service_inference.py   # Service mapping checks
│       └── output/
│           ├── __init__.py
│           ├── terminal.py     # Terminal formatter
│           └── json.py         # JSON formatter
└── tests/
    └── ...
```

## License

MIT
