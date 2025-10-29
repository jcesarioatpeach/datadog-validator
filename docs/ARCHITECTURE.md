# Architecture

**System design, module boundaries, and interfaces for Datadog Validator.**

---

## Overview

Datadog Validator follows the **bricks and studs** modular design philosophy: self-contained modules (bricks) with clear interfaces (studs) that can be regenerated independently from documentation.

### Core Principles

1. **Ruthless Simplicity** - Minimal abstractions, clear responsibilities
2. **Pure Code** - No AI, no LLMs, deterministic validation logic
3. **Validation Only** - Reports issues, never modifies files
4. **Modular Design** - Each validator is independently regeneratable
5. **Clear Interfaces** - Standard contracts between modules

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        CLI Layer                             │
│                   (cli.py - commands)                        │
└────────────┬──────────────────────────────────┬─────────────┘
             │                                   │
             ▼                                   ▼
┌─────────────────────────┐      ┌─────────────────────────────┐
│   Local Validators       │      │      API Client             │
│   (check-config)         │      │      (validate)             │
├─────────────────────────┤      ├─────────────────────────────┤
│ • Dockerfile             │      │ • Runtime Metrics           │
│ • Helm Charts            │      │ • Logs Correlation          │
│ • Dependencies           │      │ • Error Tracking            │
│ • Service Inference      │      │ • APM Traces                │
└────────────┬─────────────┘      └─────────────┬───────────────┘
             │                                   │
             │                                   │
             └───────────────┬───────────────────┘
                             ▼
                   ┌──────────────────────┐
                   │  Output Formatters   │
                   ├──────────────────────┤
                   │ • Terminal Format    │
                   │ • JSON Format        │
                   └──────────────────────┘
```

---

## Module Boundaries (Bricks)

### Brick 1: Validators

**Location:** `src/datadog_validator/validators/`

**Purpose:** Validate local configuration files for Datadog instrumentation patterns.

**Interface (Stud):**
```python
def validate_X(service_dir: str) -> dict[str, FeatureCheckResult]:
    """
    Validate specific configuration aspect.

    Args:
        service_dir: Absolute path to service root directory

    Returns:
        Dictionary mapping check names to results
    """
```

**Validators:**
- `dockerfile.py` - Dockerfile validation
- `helm.py` - Helm chart validation
- `dependencies.py` - Dependency validation
- `service_inference.py` - Deprecated pattern detection

**Dependencies:** Standard library only (no external packages)

**Regeneratable:** Yes - Each validator can be rewritten from its specification independently

**Why separate brick:** Validators are independent, have identical interfaces, and can evolve separately. Adding a new validator doesn't touch existing ones.

---

### Brick 2: API Client

**Location:** `src/datadog_validator/api_client.py`

**Purpose:** Query Datadog API to verify runtime telemetry visibility.

**Interface (Stud):**
```python
class DatadogAPIClient:
    def __init__(
        self,
        api_key: str,
        app_key: str,
        site: str = "datadoghq.com"
    ):
        """Initialize API client with credentials."""

    def check_runtime_metrics(
        self,
        service: str,
        env: str
    ) -> FeatureCheckResult:
        """Check if runtime metrics are flowing."""

    def check_logs_correlation(
        self,
        service: str,
        env: str
    ) -> FeatureCheckResult:
        """Check if logs are correlated with traces."""

    def check_error_tracking(
        self,
        service: str,
        env: str
    ) -> FeatureCheckResult:
        """Check if error tracking is capturing exceptions."""

    def check_apm_traces(
        self,
        service: str,
        env: str
    ) -> FeatureCheckResult:
        """Check if APM traces are flowing."""
```

**Dependencies:**
- `requests` for HTTP calls
- Standard library for date/time handling

**Regeneratable:** Yes - API client logic can be rewritten from specification

**Why separate brick:** API interactions are isolated from local validation, have different error modes, and may need rate limiting/retry logic.

---

### Brick 3: Output Formatters

**Location:** `src/datadog_validator/output/`

**Purpose:** Format validation results for different audiences (humans vs machines).

**Interface (Stud):**
```python
def format_terminal(
    service: str,
    results: dict[str, FeatureCheckResult]
) -> str:
    """
    Format results for terminal display (human-readable).

    Returns:
        Formatted string with colors, emojis, summary
    """

def format_json(
    service: str,
    results: dict[str, FeatureCheckResult]
) -> str:
    """
    Format results as JSON (machine-readable).

    Returns:
        JSON string suitable for parsing by other tools
    """
```

**Dependencies:**
- `json` for JSON serialization
- Standard library for formatting

**Regeneratable:** Yes - Pure formatting logic with clear inputs/outputs

**Why separate brick:** Presentation logic is separate from validation logic. Adding new formats (YAML, HTML) doesn't touch validators.

---

### Brick 4: CLI

**Location:** `src/datadog_validator/cli.py`

**Purpose:** Command-line interface orchestrating validators and formatters.

**Interface (Stud):**
```python
@click.group()
def main():
    """Datadog Validator CLI entry point."""

@main.command()
def check_config(
    service: str,
    service_dir: str,
    output: str = "terminal"
) -> None:
    """
    Check local configuration files.

    Exit code 0 if all checks pass, 1 if any fail.
    """

@main.command()
def validate(
    service: str,
    envs: list[str],
    output: str = "terminal"
) -> None:
    """
    Validate runtime telemetry via Datadog API.

    Exit code 0 if all checks pass, 1 if any fail.
    """
```

**Dependencies:**
- `click` for CLI framework
- All other bricks (validators, api_client, formatters)

**Regeneratable:** Yes - CLI orchestration can be rewritten from command specifications

**Why separate brick:** CLI is the "glue" connecting other bricks but contains no business logic. Changing CLI framework doesn't require touching validators.

---

## Data Models

### FeatureCheckResult

**Purpose:** Standardized result structure for all validation checks.

```python
from dataclasses import dataclass
from datetime import datetime

@dataclass
class FeatureCheckResult:
    """Result of validating a single Datadog feature."""

    enabled: bool
    """Is this feature properly configured?"""

    details: str
    """Human-readable explanation of result."""

    last_seen: datetime | None = None
    """When telemetry was last seen (API checks only)."""

    metrics_found: list[str] | None = None
    """Which metrics were found (API checks only)."""

    error: str | None = None
    """Error message if check failed (actionable guidance)."""
```

**Why this structure:**
- **Simple:** 5 fields cover all validation scenarios
- **Self-contained:** Everything needed to report check status
- **Extensible:** Optional fields allow adding information without breaking existing code
- **Serializable:** Easy JSON conversion for automation

**Usage patterns:**

```python
# Success case
FeatureCheckResult(
    enabled=True,
    details="Git metadata properly configured",
)

# Failure with actionable error
FeatureCheckResult(
    enabled=False,
    details="Missing DD_GIT_REPOSITORY_URL",
    error="Add DD_GIT_REPOSITORY_URL to Dockerfile"
)

# API check with metrics
FeatureCheckResult(
    enabled=True,
    details="Runtime metrics flowing",
    last_seen=datetime.now(),
    metrics_found=["trace.requests", "trace.duration"]
)
```

---

### ValidationResults

**Purpose:** Collection of feature check results for a service.

```python
# Type alias for clarity
ValidationResults = dict[str, FeatureCheckResult]

# Example
results: ValidationResults = {
    "git_metadata": FeatureCheckResult(enabled=True, ...),
    "hardcoded_vars": FeatureCheckResult(enabled=False, ...),
    "helm_labels": FeatureCheckResult(enabled=True, ...),
}
```

**Why dict structure:**
- **Dynamic:** Validators can add new checks without changing contract
- **Named:** String keys are self-documenting
- **Type-safe:** Values are strongly typed FeatureCheckResult
- **Iterable:** Easy to filter, summarize, format

---

## Validation Logic

### Dockerfile Validator

**File:** `src/datadog_validator/validators/dockerfile.py`

**Checks performed:**

1. **Git Metadata Presence**
   - Looks for `DD_GIT_REPOSITORY_URL` and `DD_GIT_COMMIT_SHA`
   - Result: Pass if both present, fail if either missing

2. **Hardcoded Variables (Anti-Pattern)**
   - Searches for hardcoded `DD_ENV`, `DD_SERVICE`, `DD_VERSION`
   - Result: Pass if none found, fail if any present
   - Error guidance: "Use Kubernetes Downward API to inject at runtime"

**Implementation approach:**
```python
def validate_dockerfile(service_dir: str) -> dict[str, FeatureCheckResult]:
    dockerfile_path = Path(service_dir) / "Dockerfile"

    if not dockerfile_path.exists():
        return {
            "git_metadata": FeatureCheckResult(
                enabled=False,
                details="Dockerfile not found",
                error="Create Dockerfile with DD_GIT_* variables"
            )
        }

    content = dockerfile_path.read_text()

    # Check 1: Git metadata
    has_repo_url = "DD_GIT_REPOSITORY_URL" in content
    has_commit_sha = "DD_GIT_COMMIT_SHA" in content

    git_result = FeatureCheckResult(
        enabled=has_repo_url and has_commit_sha,
        details="Git metadata configured" if (has_repo_url and has_commit_sha)
                else "Missing DD_GIT_* variables",
        error=None if (has_repo_url and has_commit_sha)
              else "Add DD_GIT_REPOSITORY_URL and DD_GIT_COMMIT_SHA"
    )

    # Check 2: Hardcoded variables
    hardcoded = []
    for var in ["DD_ENV", "DD_SERVICE", "DD_VERSION"]:
        if re.search(rf"ENV\s+{var}=", content):
            hardcoded.append(var)

    hardcoded_result = FeatureCheckResult(
        enabled=len(hardcoded) == 0,
        details="No hardcoded variables" if not hardcoded
                else f"Found hardcoded: {', '.join(hardcoded)}",
        error=None if not hardcoded
              else "Remove hardcoded vars, use Kubernetes Downward API"
    )

    return {
        "git_metadata": git_result,
        "hardcoded_vars": hardcoded_result,
    }
```

**Why this design:**
- **Pure function:** No side effects, deterministic
- **Clear errors:** Actionable guidance on what to fix
- **Extensible:** Easy to add new checks without breaking existing ones

---

### Helm Validator

**File:** `src/datadog_validator/validators/helm.py`

**Checks performed:**

1. **Datadog Labels**
   - Looks for `tags.datadoghq.com/env`, `tags.datadoghq.com/service`, `tags.datadoghq.com/version`
   - Validates in deployment.yaml under metadata.labels

2. **Environment Variable Injection**
   - Checks for DD_ENV, DD_SERVICE, DD_VERSION using Downward API
   - Ensures proper `valueFrom.fieldRef` configuration

**Implementation approach:**
```python
def validate_helm(service_dir: str) -> dict[str, FeatureCheckResult]:
    helm_dir = Path(service_dir) / "helm"
    deployment_path = helm_dir / "templates" / "deployment.yaml"

    if not deployment_path.exists():
        return {
            "helm_labels": FeatureCheckResult(
                enabled=False,
                details="Helm deployment.yaml not found",
                error="Create Helm chart with Datadog labels"
            )
        }

    # Parse YAML and check for labels
    import yaml
    content = yaml.safe_load(deployment_path.read_text())

    # Check for tags.datadoghq.com labels
    labels = content.get("metadata", {}).get("labels", {})
    required_labels = [
        "tags.datadoghq.com/env",
        "tags.datadoghq.com/service",
        "tags.datadoghq.com/version",
    ]

    missing_labels = [l for l in required_labels if l not in labels]

    return {
        "helm_labels": FeatureCheckResult(
            enabled=len(missing_labels) == 0,
            details="All Datadog labels present" if not missing_labels
                    else f"Missing labels: {', '.join(missing_labels)}",
            error=None if not missing_labels
                  else "Add tags.datadoghq.com labels to deployment metadata"
        )
    }
```

---

### Dependencies Validator

**File:** `src/datadog_validator/validators/dependencies.py`

**Checks performed:**

1. **Python Dependencies**
   - Looks for `ddtrace` in requirements.txt or pyproject.toml
   - Validates minimum version

2. **Go Dependencies**
   - Looks for `gopkg.in/DataDog/dd-trace-go.v1` in go.mod
   - Validates minimum version

**Implementation approach:**
```python
def validate_dependencies(service_dir: str) -> dict[str, FeatureCheckResult]:
    results = {}

    # Check Python dependencies
    req_path = Path(service_dir) / "requirements.txt"
    if req_path.exists():
        content = req_path.read_text()
        has_ddtrace = "ddtrace" in content

        results["python_ddtrace"] = FeatureCheckResult(
            enabled=has_ddtrace,
            details="ddtrace library present" if has_ddtrace
                    else "ddtrace library missing",
            error=None if has_ddtrace
                  else "Add ddtrace>=2.0.0 to requirements.txt"
        )

    # Check Go dependencies
    gomod_path = Path(service_dir) / "go.mod"
    if gomod_path.exists():
        content = gomod_path.read_text()
        has_tracer = "dd-trace-go" in content

        results["go_tracer"] = FeatureCheckResult(
            enabled=has_tracer,
            details="dd-trace-go library present" if has_tracer
                    else "dd-trace-go library missing",
            error=None if has_tracer
                  else "Add gopkg.in/DataDog/dd-trace-go.v1 to go.mod"
        )

    return results
```

---

### Service Inference Validator

**File:** `src/datadog_validator/validators/service_inference.py`

**Purpose:** Detect deprecated `DD_SERVICE_MAPPING` pattern and recommend modern alternative.

**Checks performed:**

1. **DD_SERVICE_MAPPING Detection**
   - Searches for deprecated environment variable
   - Recommends `DD_TRACE_REMOVE_INTEGRATION_SERVICE_NAMES_ENABLED=true`

**Implementation approach:**
```python
def validate_service_inference(service_dir: str) -> dict[str, FeatureCheckResult]:
    # Check Dockerfile and Helm charts for DD_SERVICE_MAPPING
    deprecated_found = False

    dockerfile = Path(service_dir) / "Dockerfile"
    if dockerfile.exists() and "DD_SERVICE_MAPPING" in dockerfile.read_text():
        deprecated_found = True

    return {
        "service_inference": FeatureCheckResult(
            enabled=not deprecated_found,
            details="Modern service inference pattern" if not deprecated_found
                    else "Deprecated DD_SERVICE_MAPPING found",
            error=None if not deprecated_found
                  else "Replace with DD_TRACE_REMOVE_INTEGRATION_SERVICE_NAMES_ENABLED=true"
        )
    }
```

---

## API Client Design

**File:** `src/datadog_validator/api_client.py`

### Authentication

```python
class DatadogAPIClient:
    def __init__(self, api_key: str, app_key: str, site: str = "datadoghq.com"):
        self.api_key = api_key
        self.app_key = app_key
        self.base_url = f"https://api.{site}"
        self.headers = {
            "DD-API-KEY": api_key,
            "DD-APPLICATION-KEY": app_key,
        }
```

### Runtime Metrics Check

**Purpose:** Verify service metrics are flowing to Datadog.

**Approach:**
1. Query Metrics API for service-specific metrics
2. Check last seen timestamp
3. Validate metrics exist within reasonable time window (1 hour)

```python
def check_runtime_metrics(self, service: str, env: str) -> FeatureCheckResult:
    query = f"avg:trace.flask.request.duration{{service:{service},env:{env}}}"

    response = requests.get(
        f"{self.base_url}/api/v1/query",
        headers=self.headers,
        params={"query": query, "from": int(time.time()) - 3600}
    )

    if response.status_code != 200:
        return FeatureCheckResult(
            enabled=False,
            details="API query failed",
            error=f"HTTP {response.status_code}: {response.text}"
        )

    data = response.json()
    series = data.get("series", [])

    if not series:
        return FeatureCheckResult(
            enabled=False,
            details="No metrics found in last hour",
            error="Check APM instrumentation and ensure traffic flowing"
        )

    last_point = series[0]["pointlist"][-1]
    last_timestamp = datetime.fromtimestamp(last_point[0] / 1000)

    return FeatureCheckResult(
        enabled=True,
        details=f"Metrics flowing, last seen {(datetime.now() - last_timestamp).seconds}s ago",
        last_seen=last_timestamp,
        metrics_found=[s["metric"] for s in series]
    )
```

---

## Output Formatting

### Terminal Formatter

**File:** `src/datadog_validator/output/terminal.py`

**Features:**
- Color-coded pass/fail (green/red)
- ✅/❌ emoji indicators
- Actionable error messages
- Summary statistics

**Implementation:**
```python
def format_terminal(service: str, results: dict[str, FeatureCheckResult]) -> str:
    lines = []
    lines.append(f"\nDatadog Validator Results - {service}")
    lines.append("=" * 50)

    passed = 0
    failed = 0

    for check_name, result in results.items():
        status = "✅ PASS" if result.enabled else "❌ FAIL"
        lines.append(f"\n{status} {check_name.replace('_', ' ').title()}")
        lines.append(f"   {result.details}")

        if result.error:
            lines.append(f"   Fix: {result.error}")

        if result.enabled:
            passed += 1
        else:
            failed += 1

    lines.append(f"\nSummary: {passed}/{passed+failed} checks passed")

    return "\n".join(lines)
```

### JSON Formatter

**File:** `src/datadog_validator/output/json.py`

**Features:**
- Valid JSON structure
- Includes all FeatureCheckResult fields
- Summary statistics
- Timestamp

**Implementation:**
```python
import json
from datetime import datetime

def format_json(service: str, results: dict[str, FeatureCheckResult]) -> str:
    output = {
        "service": service,
        "timestamp": datetime.now().isoformat(),
        "checks": {},
        "summary": {
            "total": len(results),
            "passed": sum(1 for r in results.values() if r.enabled),
            "failed": sum(1 for r in results.values() if not r.enabled),
        }
    }

    for check_name, result in results.items():
        output["checks"][check_name] = {
            "enabled": result.enabled,
            "details": result.details,
            "last_seen": result.last_seen.isoformat() if result.last_seen else None,
            "metrics_found": result.metrics_found,
            "error": result.error,
        }

    return json.dumps(output, indent=2)
```

---

## Testing Strategy

See [USER_GUIDE.md](./USER_GUIDE.md) for testing approach.

### Unit Tests (60%)

**What:** Individual validator functions, data model serialization

**Example:**
```python
def test_dockerfile_validator_success():
    # Create test Dockerfile with proper config
    with tempfile.TemporaryDirectory() as tmpdir:
        dockerfile = Path(tmpdir) / "Dockerfile"
        dockerfile.write_text("""
FROM python:3.11
ARG DD_GIT_REPOSITORY_URL
ARG DD_GIT_COMMIT_SHA
ENV DD_GIT_REPOSITORY_URL=${DD_GIT_REPOSITORY_URL}
ENV DD_GIT_COMMIT_SHA=${DD_GIT_COMMIT_SHA}
        """)

        results = validate_dockerfile(tmpdir)

        assert results["git_metadata"].enabled == True
        assert results["hardcoded_vars"].enabled == True
```

### Integration Tests (30%)

**What:** CLI commands end-to-end, real service directories

**Example:**
```python
def test_check_config_command():
    # Run CLI command on test fixture
    result = subprocess.run(
        ["datadog-validator", "check-config",
         "--service", "test-service",
         "--service-dir", "./tests/fixtures/good-service"],
        capture_output=True
    )

    assert result.returncode == 0
    assert "checks passed" in result.stdout.decode()
```

### Manual Testing (10%)

**What:** Real usage against actual services, documentation verification

---

## Extension Points

### Adding New Validators

1. Create `src/datadog_validator/validators/my_check.py`
2. Implement function with signature: `def validate_my_check(service_dir: str) -> dict[str, FeatureCheckResult]`
3. Import and call in `cli.py check_config` command
4. Add tests in `tests/test_my_check_validator.py`

See [CONTRIBUTING.md](./CONTRIBUTING.md) for detailed guide.

### Adding New Output Formats

1. Create `src/datadog_validator/output/my_format.py`
2. Implement function with signature: `def format_my_format(service: str, results: ValidationResults) -> str`
3. Add format option to CLI commands
4. Add tests

---

## Philosophy Alignment

### Ruthless Simplicity

- No unnecessary abstractions
- Each validator is <100 lines
- Standard library preferred over dependencies
- Clear, readable code over clever tricks

### Validation Only

- Never modifies files (read-only operations)
- Provides actionable guidance, not automatic fixes
- Separate tool handles corrections

### Pure Code

- No AI, no LLMs, no probabilistic behavior
- Deterministic validation logic
- Fast (<1s for local checks)
- No API costs for local validation

### Modular Design (Bricks & Studs)

- Each validator is independently regeneratable
- Clear interfaces between modules
- Adding validators doesn't touch existing code
- Documentation drives implementation

---

## Design Decisions

See `ai_working/ddd/plan.md` for complete design decision rationale.

**Key decisions:**
1. **Validation-only approach** - Separate tool for fixes
2. **Standalone submodule** - Independent versioning
3. **Pure code implementation** - No AI enhancement
4. **API client documentation-driven** - Specs before implementation
5. **Python + Go support** - Current scope

---

## Next Steps

- **Usage:** See [USER_GUIDE.md](./USER_GUIDE.md) for examples
- **Integration:** See [INTEGRATION.md](./INTEGRATION.md) for CI/CD patterns
- **Contributing:** See [CONTRIBUTING.md](./CONTRIBUTING.md) for extending validators

---

**Architecture evolves:** This design can adapt as requirements change. Bricks can be regenerated from updated specs without breaking the system.
