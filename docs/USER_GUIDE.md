# User Guide

**Complete guide to installing, configuring, and using Datadog Validator.**

---

## Table of Contents

1. [Installation](#installation)
2. [Configuration](#configuration)
3. [Usage](#usage)
4. [Local Configuration Checks](#local-configuration-checks)
5. [Runtime API Validation](#runtime-api-validation)
6. [Output Formats](#output-formats)
7. [CI/CD Integration](#cicd-integration)
8. [Common Workflows](#common-workflows)

---

## Installation

### Prerequisites

- Python 3.11 or higher
- `uv` package manager (recommended) or `pip`

### Using uv (Recommended)

```bash
# Clone the repository
git clone https://github.com/your-org/datadog-validator
cd datadog-validator

# Install with uv
make install

# Verify installation
datadog-validator --version
```

### Using pip

```bash
# Clone the repository
git clone https://github.com/your-org/datadog-validator
cd datadog-validator

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -e .

# Verify installation
datadog-validator --version
```

### Development Installation

For contributing or extending the validator:

```bash
# Install with development dependencies
uv sync --all-extras

# Run tests
make test

# Run linting
make check
```

---

## Configuration

### Environment Variables

**For API validation (optional):**

```bash
# Required for runtime telemetry validation
export DD_API_KEY="your-datadog-api-key"
export DD_APP_KEY="your-datadog-app-key"

# Optional: Override default Datadog site
export DD_SITE="datadoghq.eu"  # Default: datadoghq.com
```

**Finding your API keys:**
1. Log into Datadog
2. Navigate to Organization Settings → API Keys
3. Create or copy existing API key and Application key

**Security note:** Never commit API keys to source control. Use environment variables or secure secret management.

### Service Directory Structure

The validator expects a standard service directory structure:

```
my-service/
├── Dockerfile              # Required for Dockerfile validation
├── helm/                   # Required for Helm validation
│   ├── Chart.yaml
│   ├── values.yaml
│   └── templates/
│       └── deployment.yaml
├── requirements.txt        # Python dependencies (for Python services)
├── go.mod                  # Go dependencies (for Go services)
└── pyproject.toml          # Alternative Python dependency specification
```

Not all files are required—the validator runs checks based on what exists.

---

## Usage

### Command Overview

Datadog Validator provides two primary commands:

```bash
# Local configuration checks (no API required)
datadog-validator check-config --service SERVICE --service-dir PATH

# Runtime telemetry validation (requires Datadog API)
datadog-validator validate --service SERVICE --envs ENV1 ENV2
```

---

## Local Configuration Checks

**Purpose:** Validate configuration files without requiring Datadog API access. Runs in seconds.

### Basic Usage

```bash
datadog-validator check-config \
  --service my-service \
  --service-dir ./my-service
```

### What Gets Checked

#### 1. Dockerfile Validation

**Git Metadata Variables:**
```dockerfile
# ✅ GOOD: Git metadata for source code linking
ARG DD_GIT_REPOSITORY_URL
ARG DD_GIT_COMMIT_SHA
ENV DD_GIT_REPOSITORY_URL=${DD_GIT_REPOSITORY_URL}
ENV DD_GIT_COMMIT_SHA=${DD_GIT_COMMIT_SHA}
```

**Hardcoded Variables (Anti-Pattern):**
```dockerfile
# ❌ BAD: Hardcoded environment variables
ENV DD_ENV=production
ENV DD_SERVICE=my-service
ENV DD_VERSION=1.0.0

# ✅ GOOD: Inject at runtime via Kubernetes Downward API
# No DD_ENV, DD_SERVICE, DD_VERSION in Dockerfile
```

**Why this matters:** Hardcoding environment variables in Dockerfile creates inflexible images that can't be promoted across environments. Use Kubernetes Downward API or container orchestration to inject these at runtime.

#### 2. Helm Chart Validation

**Datadog Labels:**
```yaml
# ✅ GOOD: Proper Datadog labels
metadata:
  labels:
    tags.datadoghq.com/env: "{{ .Values.environment }}"
    tags.datadoghq.com/service: "{{ .Values.serviceName }}"
    tags.datadoghq.com/version: "{{ .Values.imageTag }}"
```

**Environment Variables:**
```yaml
# ✅ GOOD: Injecting via Downward API
env:
  - name: DD_ENV
    valueFrom:
      fieldRef:
        fieldPath: metadata.labels['tags.datadoghq.com/env']
  - name: DD_SERVICE
    valueFrom:
      fieldRef:
        fieldPath: metadata.labels['tags.datadoghq.com/service']
  - name: DD_VERSION
    valueFrom:
      fieldRef:
        fieldPath: metadata.labels['tags.datadoghq.com/version']
```

#### 3. Dependency Validation

**Python (requirements.txt or pyproject.toml):**
```txt
# ✅ GOOD: Datadog APM library present
ddtrace>=2.0.0
```

**Go (go.mod):**
```go
// ✅ GOOD: Datadog tracer present
require gopkg.in/DataDog/dd-trace-go.v1 v1.60.0
```

#### 4. Service Inference (Deprecated Pattern Detection)

**Deprecated pattern:**
```bash
# ❌ BAD: DD_SERVICE_MAPPING (deprecated)
DD_SERVICE_MAPPING="old-name:new-name"
```

**Recommended pattern:**
```bash
# ✅ GOOD: Remove integration service names
DD_TRACE_REMOVE_INTEGRATION_SERVICE_NAMES_ENABLED=true
```

**Why this changed:** Datadog evolved away from service mapping to automatic integration service name removal for cleaner service catalogs.

### Output Example

```
Datadog Validator Results - my-service
=====================================

✅ Git Metadata: PASS
   Found DD_GIT_REPOSITORY_URL and DD_GIT_COMMIT_SHA in Dockerfile

❌ Hardcoded Variables: FAIL
   Found hardcoded DD_ENV=production in Dockerfile
   Fix: Remove hardcoded variables, use Kubernetes Downward API

✅ Helm Labels: PASS
   tags.datadoghq.com labels properly configured

✅ Dependencies: PASS
   ddtrace>=2.0.0 present in requirements.txt

⚠️  Service Inference: WARNING
   DD_SERVICE_MAPPING found (deprecated)
   Fix: Use DD_TRACE_REMOVE_INTEGRATION_SERVICE_NAMES_ENABLED=true

Summary: 3/5 checks passed, 1 warning
Exit code: 1 (CI will fail)
```

### Exit Codes

- **0** = All checks passed
- **1** = One or more checks failed

This enables CI/CD integration where validation failures block deployments.

---

## Runtime API Validation

**Purpose:** Verify that telemetry is actually flowing to Datadog and visible in the platform.

### Basic Usage

```bash
# Validate single environment
datadog-validator validate \
  --service my-service \
  --envs production

# Validate multiple environments
datadog-validator validate \
  --service my-service \
  --envs production staging dev
```

### What Gets Checked

#### 1. Runtime Metrics

**Verification:** Service appears in Metrics Explorer with application metrics flowing.

**Queries executed:**
- `avg:trace.flask.request.duration{service:my-service,env:production}`
- `count:trace.requests{service:my-service,env:production}`

**Common failure reasons:**
- APM not instrumented
- Service name mismatch
- No traffic in time window

#### 2. Logs Correlation

**Verification:** Service logs are flowing to Datadog with proper correlation.

**Checks:**
- Logs contain `service:my-service` tag
- Logs contain `env:production` tag
- Trace ID correlation present

**Common failure reasons:**
- Log integration not configured
- Missing `DD_LOGS_INJECTION=true`
- Service not generating logs

#### 3. Error Tracking

**Verification:** Error tracking integration is capturing exceptions.

**Checks:**
- Errors appear in Error Tracking UI
- Stack traces are captured
- Error fingerprinting working

**Common failure reasons:**
- Error tracking not enabled
- No errors occurred (can be legitimate)
- Missing exception handling

#### 4. APM Traces

**Verification:** Service appears in APM with traces flowing.

**Checks:**
- Service in APM service list
- Traces present in last 1 hour
- Instrumentation version visible

**Common failure reasons:**
- APM not instrumented
- No traffic in time window
- Agent not receiving traces

### Output Example

```
Datadog API Validation - my-service (production)
==============================================

✅ Runtime Metrics: PASS
   Last seen: 2 minutes ago
   Metrics: trace.flask.request.duration, trace.requests

✅ Logs Correlation: PASS
   Service logs flowing with trace correlation

❌ Error Tracking: FAIL
   No errors found in last 24 hours
   This may be normal if service has no errors

✅ APM Traces: PASS
   Service active in APM, instrumentation v2.3.0

Summary: 3/4 checks passed
Note: Error tracking "failure" may be expected for stable services
```

### API Rate Limits

The validator respects Datadog API rate limits:
- Maximum 300 requests per hour (per API key)
- Implements exponential backoff on rate limit errors
- Batches queries where possible

**Best practice:** Run API validation periodically (every 15-30 minutes) rather than on every commit.

---

## Output Formats

### Terminal Format (Default)

Human-readable output with colors and formatting:

```bash
datadog-validator check-config --service my-service --service-dir .
```

**Features:**
- ✅/❌ status indicators
- Color-coded pass/fail
- Actionable error messages
- Summary statistics

### JSON Format

Machine-readable output for automation:

```bash
datadog-validator check-config \
  --service my-service \
  --service-dir . \
  --output json
```

**Example output:**
```json
{
  "service": "my-service",
  "timestamp": "2025-01-15T10:30:00Z",
  "checks": {
    "git_metadata": {
      "enabled": true,
      "details": "Git repository and commit metadata properly configured",
      "last_seen": null,
      "metrics_found": null,
      "error": null
    },
    "hardcoded_vars": {
      "enabled": false,
      "details": "Found hardcoded DD_ENV=production in Dockerfile",
      "last_seen": null,
      "metrics_found": null,
      "error": "Remove hardcoded variables, use Kubernetes Downward API"
    }
  },
  "summary": {
    "total": 5,
    "passed": 3,
    "failed": 2,
    "warnings": 0
  }
}
```

**Use cases:**
- Parse validation results in scripts
- Store results in databases
- Integrate with monitoring systems
- Generate reports across multiple services

---

## CI/CD Integration

See [INTEGRATION.md](./INTEGRATION.md) for comprehensive CI/CD patterns.

### Quick CI/CD Example (GitHub Actions)

```yaml
name: Validate Datadog Configuration

on:
  pull_request:
    branches: [main]
  push:
    branches: [main]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Install Datadog Validator
        run: |
          git clone https://github.com/your-org/datadog-validator
          cd datadog-validator
          make install

      - name: Validate Configuration
        run: |
          datadog-validator check-config \
            --service ${{ github.event.repository.name }} \
            --service-dir .

      # This step only runs if validation passes (exit 0)
      - name: Deploy
        if: success()
        run: echo "Validation passed, proceeding with deployment"
```

### Exit Code Handling

```bash
# Run validation
if datadog-validator check-config --service my-service --service-dir .; then
  echo "✅ Validation passed"
  # Continue with deployment
else
  echo "❌ Validation failed"
  # Block deployment
  exit 1
fi
```

---

## Common Workflows

### 1. Initial Service Setup

**Goal:** Validate Datadog configuration for a new service before deployment.

```bash
# Step 1: Check local configuration
cd my-new-service
datadog-validator check-config --service my-new-service --service-dir .

# Step 2: Fix any issues reported

# Step 3: Deploy to dev environment

# Step 4: Validate runtime telemetry
export DD_API_KEY="your-key"
export DD_APP_KEY="your-app-key"
datadog-validator validate --service my-new-service --envs dev

# Step 5: Fix any runtime issues

# Step 6: Promote to production with confidence
```

### 2. Auditing Existing Services

**Goal:** Identify configuration drift across multiple services.

```bash
# Create audit script
#!/bin/bash
for service in service1 service2 service3; do
  echo "Validating $service..."
  datadog-validator check-config \
    --service $service \
    --service-dir ./$service \
    --output json > results/$service.json
done

# Analyze results
python analyze_results.py results/*.json
```

### 3. Pre-Deployment Validation

**Goal:** Ensure changes don't break Datadog instrumentation.

```bash
# In CI pipeline before deployment
datadog-validator check-config \
  --service $SERVICE_NAME \
  --service-dir . || exit 1

echo "Configuration validated, proceeding with deployment"
```

### 4. Troubleshooting Missing Telemetry

**Goal:** Diagnose why telemetry isn't appearing in Datadog.

```bash
# Step 1: Check local configuration
datadog-validator check-config --service my-service --service-dir .

# Step 2: Check runtime telemetry
datadog-validator validate --service my-service --envs production

# Step 3: Review specific failures for root cause
# Common issues:
# - Missing DD_LOGS_INJECTION=true for logs
# - Wrong service name in queries
# - Agent not configured properly
```

---

## Troubleshooting

For comprehensive troubleshooting guidance, see [TROUBLESHOOTING.md](./TROUBLESHOOTING.md).

### Quick Fixes

**"Command not found: datadog-validator"**
```bash
# Ensure virtual environment is activated
source .venv/bin/activate

# Or reinstall
make install
```

**"API authentication failed"**
```bash
# Verify API keys are set
echo $DD_API_KEY
echo $DD_APP_KEY

# Test API connectivity
curl -X GET "https://api.datadoghq.com/api/v1/validate" \
  -H "DD-API-KEY: $DD_API_KEY" \
  -H "DD-APPLICATION-KEY: $DD_APP_KEY"
```

**"No Dockerfile found"**
```bash
# Verify service directory structure
ls -la /path/to/service

# Use correct --service-dir path
datadog-validator check-config \
  --service my-service \
  --service-dir /full/path/to/service
```

---

## Next Steps

- **Integration:** Set up CI/CD validation with [INTEGRATION.md](./INTEGRATION.md)
- **Architecture:** Understand system design in [ARCHITECTURE.md](./ARCHITECTURE.md)
- **Contributing:** Extend the validator with [CONTRIBUTING.md](./CONTRIBUTING.md)

---

**Questions or issues?** See [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) or file a GitHub issue.
