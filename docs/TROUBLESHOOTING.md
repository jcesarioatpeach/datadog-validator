# Troubleshooting Guide

**Common issues, debugging techniques, and solutions for Datadog Validator.**

---

## Quick Diagnostics

### Is the validator installed correctly?

```bash
# Check installation
which datadog-validator
datadog-validator --version

# If not found, reinstall
cd datadog-validator
make install
source .venv/bin/activate  # Activate virtual environment
```

### Can you run basic commands?

```bash
# Test help output
datadog-validator --help
datadog-validator check-config --help
datadog-validator validate --help
```

### Are your API credentials set?

```bash
# Check environment variables
echo $DD_API_KEY
echo $DD_APP_KEY

# Test API connectivity
curl -X GET "https://api.datadoghq.com/api/v1/validate" \
  -H "DD-API-KEY: $DD_API_KEY" \
  -H "DD-APPLICATION-KEY: $DD_APP_KEY"
```

---

## Installation Issues

### "Command not found: datadog-validator"

**Symptom:**
```bash
$ datadog-validator check-config
bash: datadog-validator: command not found
```

**Cause:** Virtual environment not activated or validator not installed.

**Solution:**
```bash
# Navigate to validator directory
cd /path/to/datadog-validator

# Activate virtual environment
source .venv/bin/activate

# Verify installation
which datadog-validator

# If still not found, reinstall
make install
```

**Alternative (system-wide install):**
```bash
# Install globally (not recommended for development)
pip install -e /path/to/datadog-validator

# Verify
datadog-validator --version
```

---

### "No module named 'datadog_validator'"

**Symptom:**
```python
ModuleNotFoundError: No module named 'datadog_validator'
```

**Cause:** Package not installed or wrong Python environment.

**Solution:**
```bash
# Ensure correct Python environment
which python
python --version  # Should be 3.11+

# Reinstall package
cd /path/to/datadog-validator
pip install -e .

# Verify import
python -c "import datadog_validator; print('OK')"
```

---

### "ImportError: cannot import name 'X'"

**Symptom:**
```python
ImportError: cannot import name 'FeatureCheckResult' from 'datadog_validator.api_client'
```

**Cause:** Stale Python cache or incomplete installation.

**Solution:**
```bash
# Clear Python cache
find . -type d -name __pycache__ -exec rm -rf {} +
find . -name "*.pyc" -delete

# Reinstall
pip install -e . --force-reinstall

# Verify
python -c "from datadog_validator.api_client import FeatureCheckResult; print('OK')"
```

---

## Configuration File Issues

### "No Dockerfile found"

**Symptom:**
```
❌ Git Metadata: FAIL
   Dockerfile not found
```

**Cause:** Incorrect service directory path or missing Dockerfile.

**Debug:**
```bash
# Check current directory
pwd

# List files
ls -la

# Verify Dockerfile exists
test -f Dockerfile && echo "Found" || echo "Not found"

# Check in subdirectory
find . -name Dockerfile
```

**Solution:**
```bash
# Use correct service directory path
datadog-validator check-config \
  --service my-service \
  --service-dir /full/path/to/service

# Or navigate to service directory first
cd /path/to/service
datadog-validator check-config \
  --service my-service \
  --service-dir .
```

---

### "No Helm charts found"

**Symptom:**
```
⚠️  Helm Labels: SKIP
   Helm deployment.yaml not found
```

**Cause:** Missing Helm chart or non-standard directory structure.

**Debug:**
```bash
# Check Helm directory structure
ls -la helm/
ls -la helm/templates/

# Find deployment files
find . -name "deployment.yaml"
```

**Expected structure:**
```
my-service/
├── Dockerfile
└── helm/
    ├── Chart.yaml
    ├── values.yaml
    └── templates/
        └── deployment.yaml
```

**Solution:**

If Helm charts exist but in different location:
```bash
# Option 1: Move charts to standard location
mkdir -p helm/templates
mv kubernetes/deployment.yaml helm/templates/

# Option 2: Create symlink
ln -s kubernetes helm
```

If no Helm charts exist:
- This check will be skipped (not a failure)
- Consider adding Helm charts for better Kubernetes deployment management

---

### "Cannot parse YAML"

**Symptom:**
```
❌ Helm Labels: FAIL
   YAML parsing error: while parsing...
```

**Cause:** Invalid YAML syntax in Helm templates.

**Debug:**
```bash
# Validate YAML syntax
python -c "import yaml; yaml.safe_load(open('helm/templates/deployment.yaml'))"

# Or use yamllint
yamllint helm/templates/deployment.yaml
```

**Common YAML issues:**
- Inconsistent indentation (use spaces, not tabs)
- Missing quotes around special characters
- Unclosed brackets or braces

**Solution:**
```bash
# Fix YAML formatting
# Use a YAML formatter or IDE with YAML support

# Verify fix
python -c "import yaml; yaml.safe_load(open('helm/templates/deployment.yaml'))"
```

---

## API Validation Issues

### "API authentication failed"

**Symptom:**
```
❌ Runtime Metrics: FAIL
   HTTP 403: Forbidden - API key invalid
```

**Cause:** Missing, incorrect, or expired API credentials.

**Debug:**
```bash
# Check if credentials are set
env | grep DD_

# Test API manually
curl -X GET "https://api.datadoghq.com/api/v1/validate" \
  -H "DD-API-KEY: $DD_API_KEY" \
  -H "DD-APPLICATION-KEY: $DD_APP_KEY"
```

**Solution:**

1. **Find your API keys:**
   - Log into Datadog
   - Navigate to Organization Settings → API Keys
   - Copy API Key and Application Key

2. **Set environment variables:**
```bash
export DD_API_KEY="your-api-key-here"
export DD_APP_KEY="your-app-key-here"

# Verify
echo $DD_API_KEY
```

3. **Test API access:**
```bash
datadog-validator validate \
  --service test-service \
  --envs production
```

**Security note:** Never commit API keys to source control. Use environment variables or secret management.

---

### "No metrics found in last hour"

**Symptom:**
```
❌ Runtime Metrics: FAIL
   No metrics found in last hour
   Fix: Check APM instrumentation and ensure traffic flowing
```

**Cause:** Service not sending metrics, wrong service name, or no traffic.

**Debug checklist:**

1. **Verify service is deployed and running:**
```bash
kubectl get pods -l app=my-service
```

2. **Check service name matches:**
```bash
# In your application
echo $DD_SERVICE

# Should match validator command
datadog-validator validate --service <SAME_NAME>
```

3. **Verify traffic is flowing:**
```bash
# Send test requests to service
curl https://my-service.example.com/health
```

4. **Check Datadog Agent status:**
```bash
# If agent is sidecar
kubectl exec -it my-service-pod -c datadog-agent -- agent status

# Check trace-agent
kubectl logs my-service-pod -c datadog-agent | grep trace
```

5. **Verify APM instrumentation:**
```python
# Python - check ddtrace is imported
import ddtrace
print(ddtrace.__version__)

# Go - check tracer initialized
import "gopkg.in/DataDog/dd-trace-go.v1/ddtrace/tracer"
tracer.Start()
```

**Common solutions:**

- **Wrong service name:** Ensure `DD_SERVICE` matches `--service` parameter
- **No traffic:** Generate traffic to the service
- **APM not instrumented:** Add `ddtrace` to dependencies and instrument code
- **Agent not running:** Check Datadog Agent deployment

---

### "Rate limit exceeded"

**Symptom:**
```
❌ Runtime Metrics: FAIL
   HTTP 429: Rate limit exceeded
```

**Cause:** Too many API requests in short time period.

**Datadog API limits:**
- 300 requests per hour per API key (default)
- Rate limits vary by endpoint

**Solution:**

1. **Wait and retry:**
```bash
# Wait 5 minutes
sleep 300
datadog-validator validate --service my-service --envs production
```

2. **Reduce validation frequency:**
```bash
# Instead of validating all envs frequently
datadog-validator validate --service my-service --envs dev staging prod

# Validate one env at a time
datadog-validator validate --service my-service --envs production
```

3. **Use local checks more often:**
```bash
# Fast, no API calls, unlimited
datadog-validator check-config --service my-service --service-dir .
```

**Best practice:** Run API validation periodically (every 15-30 minutes), not on every commit.

---

### "Service not found in Datadog"

**Symptom:**
```
❌ APM Traces: FAIL
   Service not found in APM service list
```

**Cause:** Service never sent traces or wrong service name.

**Debug:**

1. **Check Datadog APM UI:**
   - Navigate to APM → Services
   - Search for your service name
   - If not found, service hasn't sent traces

2. **Verify APM instrumentation:**
```python
# Python - check instrumentation
import ddtrace
ddtrace.patch_all()  # Should be early in app startup

# Check tracer is active
from ddtrace import tracer
print(tracer.enabled)  # Should be True
```

3. **Check environment variables:**
```bash
# Required for APM
DD_SERVICE=my-service
DD_ENV=production
DD_VERSION=1.0.0

# Enable trace debug logging
DD_TRACE_DEBUG=true
```

4. **Verify Agent connectivity:**
```bash
# Check agent endpoint
DD_AGENT_HOST=localhost  # or sidecar IP
DD_TRACE_AGENT_PORT=8126
```

**Solution:**

If service genuinely doesn't send traces:
1. Add APM instrumentation to application code
2. Ensure Datadog Agent is running and accessible
3. Verify `DD_SERVICE`, `DD_ENV`, `DD_VERSION` are set
4. Send test traffic to generate traces

If service name is wrong:
```bash
# Use exact service name from Datadog UI
datadog-validator validate --service correct-service-name --envs production
```

---

## Validation Result Issues

### "All checks show SKIP"

**Symptom:**
```
⚠️  Git Metadata: SKIP
⚠️  Hardcoded Vars: SKIP
⚠️  Helm Labels: SKIP
```

**Cause:** No relevant configuration files found.

**Debug:**
```bash
# Verify service directory contents
ls -la /path/to/service

# Check for expected files
test -f Dockerfile && echo "Dockerfile: Found"
test -d helm && echo "Helm: Found"
test -f requirements.txt && echo "Requirements: Found"
```

**Solution:**

Validator only checks files that exist. If all checks are skipped:
1. Verify correct service directory path
2. Ensure service has Dockerfile, Helm charts, or dependencies
3. Consider adding missing configuration

---

### "Check passes but should fail"

**Symptom:** Validator reports PASS but configuration is actually incorrect.

**Debug:**
```bash
# Run with verbose output to see what's checked
datadog-validator check-config \
  --service my-service \
  --service-dir . \
  --output json | jq '.checks'
```

**Common causes:**

1. **Check logic bug** - Report issue on GitHub
2. **Configuration edge case** - Validator doesn't catch this pattern yet
3. **False positive** - Configuration looks correct to validator but fails at runtime

**Solution:**
- File GitHub issue with example configuration
- Use runtime validation (`validate` command) to catch issues local checks miss
- Consider contributing validator improvement (see [CONTRIBUTING.md](./CONTRIBUTING.md))

---

## CI/CD Issues

### "Validation passes locally but fails in CI"

**Symptom:** `check-config` succeeds locally but exits 1 in CI pipeline.

**Common causes:**

1. **Different paths:**
```yaml
# CI might be in different directory
- run: datadog-validator check-config --service my-service --service-dir .
```

2. **Missing files in repository:**
```bash
# Check .gitignore isn't excluding required files
cat .gitignore
```

3. **Different Python version:**
```yaml
# Ensure CI uses Python 3.11+
- uses: actions/setup-python@v5
  with:
    python-version: '3.11'
```

**Debug in CI:**
```yaml
- name: Debug environment
  run: |
    pwd
    ls -la
    python --version
    which datadog-validator
    datadog-validator --version
```

---

### "CI pipeline times out"

**Symptom:** Validation step exceeds time limit and gets killed.

**Cause:** API validation is slow or hanging.

**Solution:**

1. **Add timeout:**
```yaml
- name: Validate
  timeout-minutes: 5
  run: datadog-validator validate --service my-service --envs production
```

2. **Use local checks in CI (fast):**
```yaml
- name: Fast local validation
  run: datadog-validator check-config --service my-service --service-dir .
```

3. **Separate runtime validation to scheduled job:**
```yaml
# Don't run API validation on every commit
# Use cron job or separate workflow
on:
  schedule:
    - cron: '0 */6 * * *'  # Every 6 hours
```

---

## Performance Issues

### "Validation is slow"

**Symptom:** `check-config` takes >5 seconds.

**Expected performance:**
- Local checks: <1 second
- API validation: 2-10 seconds (depends on API latency)

**Debug:**
```bash
# Time the validation
time datadog-validator check-config --service my-service --service-dir .
```

**Common causes:**
- Large Helm charts (slow YAML parsing)
- Network-mounted filesystems (slow file I/O)
- Validator bug (report on GitHub)

**Solution:**
- Use SSD for service directories
- Simplify Helm templates if excessively complex
- Report performance issues with timing details

---

## Error Messages

### "Exit code 1 but no error shown"

**Symptom:** Command exits 1 but terminal output looks fine.

**Cause:** Some check failed but output format hides it.

**Debug:**
```bash
# Use JSON output to see all checks
datadog-validator check-config \
  --service my-service \
  --service-dir . \
  --output json | jq '.summary'

# Check exit code explicitly
echo $?  # 0 = success, 1 = failure
```

**Solution:**
- Review all checks in JSON output
- Look for `"enabled": false` in any check
- Fix failing checks even if terminal output is unclear

---

## Getting Help

### Before Filing an Issue

1. **Check this troubleshooting guide**
2. **Review relevant documentation:**
   - [USER_GUIDE.md](./USER_GUIDE.md) - Usage examples
   - [ARCHITECTURE.md](./ARCHITECTURE.md) - How it works
   - [INTEGRATION.md](./INTEGRATION.md) - CI/CD patterns

3. **Gather diagnostic information:**
```bash
# Version info
datadog-validator --version
python --version

# Environment
env | grep DD_

# File structure
tree -L 2 /path/to/service

# Run with verbose output
datadog-validator check-config \
  --service my-service \
  --service-dir . \
  --output json > debug.json
```

### Filing a GitHub Issue

**Include:**
1. **Symptom:** What happened vs what you expected
2. **Command:** Exact command you ran
3. **Output:** Full terminal output or JSON output
4. **Environment:** Python version, OS, validator version
5. **Configuration:** Relevant config files (Dockerfile, Helm charts)

**Good issue template:**
```markdown
## Symptom
Validation passes locally but fails in CI with exit code 1

## Command
datadog-validator check-config --service my-service --service-dir .

## Output
<paste full output>

## Environment
- Python: 3.11.2
- OS: Ubuntu 22.04
- Validator version: 0.1.0

## Configuration
<attach or paste relevant config files>
```

---

## Common Patterns

### "Works in dev but not production"

**Likely cause:** Environment-specific configuration.

**Check:**
1. Environment variables differ between dev and prod
2. Service name differs (`DD_SERVICE`)
3. Datadog Agent configuration differs

**Solution:**
```bash
# Validate both environments explicitly
datadog-validator validate --service my-service --envs dev production

# Compare results
```

---

### "Validation results inconsistent"

**Symptom:** Running same command twice gives different results.

**Possible causes:**
1. **API checks:** Telemetry is time-based (metrics come and go)
2. **File changes:** Configuration files modified between runs
3. **Network issues:** API requests timing out intermittently

**Solution:**
- Use local checks (`check-config`) for consistent results
- API checks (`validate`) reflect current state, may vary over time
- Run multiple times and look for patterns

---

## Advanced Debugging

### Enable Debug Logging

```python
# Add to validator code if needed
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Inspect API Responses

```bash
# Use curl to see exact API responses
curl -v -X GET \
  "https://api.datadoghq.com/api/v1/query?query=avg:trace.requests{service:my-service}" \
  -H "DD-API-KEY: $DD_API_KEY" \
  -H "DD-APPLICATION-KEY: $DD_APP_KEY"
```

### Test Individual Validators

```python
# Test validator directly
from datadog_validator.validators.dockerfile import validate_dockerfile

results = validate_dockerfile("/path/to/service")
print(results)
```

---

## Next Steps

- **Usage guide:** [USER_GUIDE.md](./USER_GUIDE.md)
- **Architecture:** [ARCHITECTURE.md](./ARCHITECTURE.md)
- **Contributing:** [CONTRIBUTING.md](./CONTRIBUTING.md)

---

**Still stuck?** File a GitHub issue with diagnostic information above.
