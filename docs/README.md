# Datadog Validator

**Automated validation of Datadog telemetry configuration across your services.**

---

## What It Is

Datadog Validator is a pure-code validation tool that checks whether your services are properly instrumented with Datadog telemetry. It validates both local configuration files (Dockerfile, Helm charts, dependencies) and runtime telemetry visibility via the Datadog API.

The tool identifies configuration gaps, deprecated patterns, and missing instrumentation—providing clear, actionable guidance on what to fix without making changes itself.

**Core Principle:** Validate and report. The validator tells you what's wrong; a separate fixer tool (AI-enhanced) handles corrections.

---

## Why It Matters

**The Problem:** Datadog telemetry configuration evolves across "generations"—what worked 2 years ago is now deprecated. Services accumulate configuration drift, missing features, and outdated patterns. Manual verification is time-consuming and error-prone.

**The Solution:** Automated validation that:
- Detects multiple generations of Datadog configuration patterns
- Identifies missing or deprecated instrumentation
- Validates both local config files AND runtime telemetry visibility
- Provides actionable guidance with exact fix instructions
- Integrates into CI/CD pipelines via exit codes and JSON output
- Runs without requiring Datadog API access (local checks)

**Real Impact:** Running the validator against existing services revealed:
- `communicator`: 77.8% pass rate (7/9 checks) - well-configured modern service
- `webhooks`: 44.4% pass rate (4/9 checks) - legacy service needing updates

---

## Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/your-org/datadog-validator
cd datadog-validator

# Install dependencies
make install
```

### Basic Usage

**Check local configuration files:**
```bash
datadog-validator check-config \
  --service my-service \
  --service-dir ./my-service
```

**Validate runtime telemetry via Datadog API:**
```bash
export DD_API_KEY="your-api-key"
export DD_APP_KEY="your-app-key"

datadog-validator validate \
  --service my-service \
  --envs prod staging
```

**CI/CD Integration:**
```bash
# Exit code 1 if any checks fail (fails CI pipeline)
datadog-validator check-config --service my-service --service-dir .
```

---

## What It Checks

### Local Configuration Validation (No API Required)

**Dockerfile:**
- Git metadata variables (`DD_GIT_REPOSITORY_URL`, `DD_GIT_COMMIT_SHA`)
- Hardcoded environment variables (anti-pattern: `DD_ENV`, `DD_SERVICE`, `DD_VERSION`)
- Version tagging strategy

**Helm Charts:**
- Datadog labels (`tags.datadoghq.com/*`)
- Environment variables passed to containers
- Service mesh integration

**Dependencies:**
- Datadog library versions
- Trace instrumentation libraries
- APM middleware dependencies

**Service Inference (Deprecated Pattern Detection):**
- `DD_SERVICE_MAPPING` usage (deprecated)
- Recommended: `DD_TRACE_REMOVE_INTEGRATION_SERVICE_NAMES_ENABLED=true`

### Runtime Telemetry Validation (Requires Datadog API)

**Metrics:**
- Service appearing in metrics explorer
- Key application metrics present

**Logs:**
- Log correlation configured
- Service logs flowing to Datadog

**Error Tracking:**
- Error tracking integration enabled
- Errors being captured

**Traces (APM):**
- Service appearing in APM service list
- Trace data flowing

---

## Output Formats

### Terminal (Human-Readable)

```
Datadog Validator Results - my-service
=====================================

✅ Git Metadata: PASS
   Git repository and commit metadata properly configured

❌ Hardcoded Variables: FAIL
   Found hardcoded DD_ENV=production in Dockerfile
   Fix: Remove hardcoded variables, use Kubernetes Downward API

✅ Helm Labels: PASS
   tags.datadoghq.com labels present

Summary: 2/3 checks passed
```

### JSON (Machine-Readable)

```json
{
  "service": "my-service",
  "checks": {
    "git_metadata": {
      "enabled": true,
      "details": "Git repository and commit metadata properly configured"
    },
    "hardcoded_vars": {
      "enabled": false,
      "details": "Found hardcoded DD_ENV=production in Dockerfile",
      "error": "Remove hardcoded variables, use Kubernetes Downward API"
    }
  },
  "summary": {
    "total": 3,
    "passed": 2,
    "failed": 1
  }
}
```

---

## Documentation Structure

- **[USER_GUIDE.md](./USER_GUIDE.md)** - Complete usage guide with installation, configuration, and examples
- **[ARCHITECTURE.md](./ARCHITECTURE.md)** - System design, module boundaries, and interfaces
- **[INTEGRATION.md](./INTEGRATION.md)** - CI/CD patterns, automation, and exit code handling
- **[TROUBLESHOOTING.md](./TROUBLESHOOTING.md)** - Common issues and debugging techniques
- **[CONTRIBUTING.md](./CONTRIBUTING.md)** - How to add validators, formatters, and tests
- **[CHANGELOG.md](./CHANGELOG.md)** - Version history and breaking changes

---

## Design Philosophy

### Validation-Only Approach

The validator **reports issues** with actionable guidance but **never modifies** configuration files or code. This separation ensures:
- Predictable behavior (read-only operations)
- Safe to run in any environment
- Clear audit trail of what needs changing
- Separate tool (AI-enhanced fixer) handles corrections with human oversight

### Pure Code Implementation

No AI enhancement, no LLM calls, no probabilistic behavior. The validator uses deterministic logic to check configuration against known patterns. This provides:
- Fast, reliable validation (<1 second typical)
- No API costs or rate limits
- Consistent results across runs
- Simple debugging (no black-box inference)

### CI/CD First Design

Exit codes, JSON output, and clear error messages are designed for automation:
- Exit code 0 = all checks pass (CI continues)
- Exit code 1 = any check fails (CI fails)
- JSON output parseable by other tools
- Human-readable terminal output for developers

---

## Supported Languages

- **Python** - Validated via dependencies and Dockerfile patterns
- **Go** - Validated via go.mod and Dockerfile patterns

Additional language support can be added by contributing new validators. See [CONTRIBUTING.md](./CONTRIBUTING.md).

---

## Next Steps

1. **Install:** Follow [USER_GUIDE.md](./USER_GUIDE.md) for detailed installation instructions
2. **Run locally:** Validate your service configuration files
3. **Integrate CI/CD:** Add validation to your deployment pipeline (see [INTEGRATION.md](./INTEGRATION.md))
4. **Extend:** Add custom validators for your organization's patterns (see [CONTRIBUTING.md](./CONTRIBUTING.md))

---

## Support and Contributing

- **Issues:** Report bugs and request features via GitHub Issues
- **Contributing:** See [CONTRIBUTING.md](./CONTRIBUTING.md) for development setup and guidelines
- **Architecture:** Understand the system design in [ARCHITECTURE.md](./ARCHITECTURE.md)

---

**Built with the Amplifier philosophy:** Ruthless simplicity, pure code solutions, and clear separation of concerns.
