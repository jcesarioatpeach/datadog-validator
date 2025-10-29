# Integration Guide

**CI/CD patterns, automation, and exit code handling for Datadog Validator.**

---

## Overview

Datadog Validator is designed for automation. Exit codes, JSON output, and clear error messages enable seamless integration into CI/CD pipelines.

**Key principle:** Validation failures block deployments. If Datadog configuration is broken, catch it before production.

---

## Exit Codes

All commands follow standard UNIX exit code conventions:

- **Exit 0** - All checks passed (validation successful)
- **Exit 1** - One or more checks failed (validation failed)

**CI/CD behavior:**
- Exit 0 → Pipeline continues
- Exit 1 → Pipeline fails, blocks deployment

**Example:**
```bash
# This will exit 1 if validation fails
datadog-validator check-config --service my-service --service-dir .

# Subsequent commands only run if validation passes
echo "Deploying to production..."
```

---

## GitHub Actions Integration

### Basic Validation Workflow

```yaml
name: Validate Datadog Configuration

on:
  pull_request:
    branches: [main]
  push:
    branches: [main]

jobs:
  validate-datadog:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install datadog-validator
        run: |
          # Clone validator (or use published package when available)
          git clone https://github.com/your-org/datadog-validator
          cd datadog-validator
          pip install -e .

      - name: Validate local configuration
        run: |
          datadog-validator check-config \
            --service ${{ github.event.repository.name }} \
            --service-dir .

      # This step only runs if validation passes
      - name: Build Docker image
        if: success()
        run: docker build -t my-service:${{ github.sha }} .
```

### Advanced: Multi-Environment Validation

```yaml
name: Validate Datadog Telemetry

on:
  pull_request:
    branches: [main]
  push:
    branches: [main]

jobs:
  validate-local:
    name: Validate Local Config
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Install validator
        run: |
          git clone https://github.com/your-org/datadog-validator
          cd datadog-validator && pip install -e .

      - name: Check configuration files
        run: |
          datadog-validator check-config \
            --service ${{ github.event.repository.name }} \
            --service-dir .

  validate-runtime:
    name: Validate Runtime Telemetry
    runs-on: ubuntu-latest
    needs: validate-local
    if: github.ref == 'refs/heads/main'

    steps:
      - uses: actions/checkout@v4

      - name: Install validator
        run: |
          git clone https://github.com/your-org/datadog-validator
          cd datadog-validator && pip install -e .

      - name: Check runtime telemetry
        env:
          DD_API_KEY: ${{ secrets.DD_API_KEY }}
          DD_APP_KEY: ${{ secrets.DD_APP_KEY }}
        run: |
          datadog-validator validate \
            --service ${{ github.event.repository.name }} \
            --envs dev staging production \
            --output json > validation-results.json

      - name: Upload validation results
        uses: actions/upload-artifact@v4
        with:
          name: datadog-validation-results
          path: validation-results.json
```

---

## GitLab CI Integration

### Basic Pipeline

```yaml
stages:
  - validate
  - build
  - deploy

validate-datadog:
  stage: validate
  image: python:3.11
  script:
    - pip install git+https://github.com/your-org/datadog-validator
    - |
      datadog-validator check-config \
        --service $CI_PROJECT_NAME \
        --service-dir .
  only:
    - merge_requests
    - main

build-image:
  stage: build
  # Only runs if validate-datadog succeeds
  needs: [validate-datadog]
  script:
    - docker build -t $CI_PROJECT_NAME:$CI_COMMIT_SHA .
```

### With Runtime Validation

```yaml
validate-runtime:
  stage: validate
  image: python:3.11
  script:
    - pip install git+https://github.com/your-org/datadog-validator
    - |
      datadog-validator validate \
        --service $CI_PROJECT_NAME \
        --envs $DEPLOY_ENV \
        --output json | tee validation.json
  artifacts:
    reports:
      dotenv: validation.json
    when: always
  only:
    - main
  variables:
    DD_API_KEY: $DD_API_KEY
    DD_APP_KEY: $DD_APP_KEY
```

---

## Jenkins Integration

### Declarative Pipeline

```groovy
pipeline {
    agent any

    environment {
        DD_API_KEY = credentials('datadog-api-key')
        DD_APP_KEY = credentials('datadog-app-key')
    }

    stages {
        stage('Validate Datadog Config') {
            steps {
                sh '''
                    pip install git+https://github.com/your-org/datadog-validator
                    datadog-validator check-config \
                        --service ${JOB_NAME} \
                        --service-dir .
                '''
            }
        }

        stage('Build') {
            // Only runs if validation passes
            steps {
                sh 'docker build -t my-service:${BUILD_NUMBER} .'
            }
        }

        stage('Validate Runtime') {
            when {
                branch 'main'
            }
            steps {
                sh '''
                    datadog-validator validate \
                        --service ${JOB_NAME} \
                        --envs dev staging production \
                        --output json > validation-results.json
                '''
                archiveArtifacts artifacts: 'validation-results.json'
            }
        }

        stage('Deploy') {
            when {
                branch 'main'
            }
            steps {
                sh './deploy.sh'
            }
        }
    }

    post {
        failure {
            echo 'Datadog validation failed - deployment blocked'
        }
    }
}
```

---

## CircleCI Integration

```yaml
version: 2.1

jobs:
  validate-datadog:
    docker:
      - image: python:3.11
    steps:
      - checkout
      - run:
          name: Install validator
          command: pip install git+https://github.com/your-org/datadog-validator
      - run:
          name: Validate configuration
          command: |
            datadog-validator check-config \
              --service $CIRCLE_PROJECT_REPONAME \
              --service-dir .

  build:
    docker:
      - image: docker:latest
    steps:
      - checkout
      - setup_remote_docker
      - run:
          name: Build Docker image
          command: docker build -t my-service:$CIRCLE_SHA1 .

workflows:
  version: 2
  validate-and-deploy:
    jobs:
      - validate-datadog
      - build:
          requires:
            - validate-datadog
```

---

## Pre-Commit Hook Integration

### Local Development Validation

**Setup:**
```bash
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: datadog-validator
        name: Validate Datadog Config
        entry: datadog-validator check-config --service my-service --service-dir .
        language: system
        pass_filenames: false
```

**Install:**
```bash
pip install pre-commit
pre-commit install
```

**Behavior:**
- Runs on `git commit`
- Blocks commit if validation fails
- Fast feedback loop (<1s for local checks)

---

## Makefile Integration

### Project Makefile

```makefile
.PHONY: validate-datadog
validate-datadog:
	@echo "Validating Datadog configuration..."
	@datadog-validator check-config \
		--service $(shell basename $(PWD)) \
		--service-dir .

.PHONY: validate-datadog-runtime
validate-datadog-runtime:
	@echo "Validating runtime telemetry..."
	@datadog-validator validate \
		--service $(shell basename $(PWD)) \
		--envs dev staging production

.PHONY: ci
ci: test lint validate-datadog
	@echo "All CI checks passed"

.PHONY: deploy
deploy: ci
	@echo "Deploying to production..."
	@./deploy.sh
```

**Usage:**
```bash
# Run all CI checks including Datadog validation
make ci

# Deploy (blocks if validation fails)
make deploy
```

---

## Docker Integration

### Dockerfile Multi-Stage Build

```dockerfile
# Stage 1: Validation
FROM python:3.11-slim AS validator

# Install datadog-validator
RUN pip install git+https://github.com/your-org/datadog-validator

# Copy service files
COPY . /app
WORKDIR /app

# Validate configuration
RUN datadog-validator check-config \
    --service my-service \
    --service-dir .

# Stage 2: Application
FROM python:3.11-slim

# Copy validated application
COPY --from=validator /app /app
WORKDIR /app

# Install dependencies
RUN pip install -r requirements.txt

CMD ["python", "app.py"]
```

**Behavior:**
- Validation runs during image build
- Build fails if validation fails
- Invalid images never get created

---

## Kubernetes Integration

### Init Container Pattern

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-service
spec:
  template:
    spec:
      initContainers:
        - name: validate-datadog
          image: python:3.11-slim
          command:
            - sh
            - -c
            - |
              pip install git+https://github.com/your-org/datadog-validator
              datadog-validator check-config \
                --service my-service \
                --service-dir /config
          volumeMounts:
            - name: config
              mountPath: /config

      containers:
        - name: my-service
          image: my-service:latest
          # Application only starts if validation passes

      volumes:
        - name: config
          configMap:
            name: my-service-config
```

**Behavior:**
- Init container runs before main container
- Pod fails to start if validation fails
- Kubernetes won't schedule invalid deployments

---

## JSON Output for Automation

### Parsing Validation Results

```python
import json
import subprocess
import sys

# Run validation and capture JSON output
result = subprocess.run(
    [
        "datadog-validator", "check-config",
        "--service", "my-service",
        "--service-dir", ".",
        "--output", "json"
    ],
    capture_output=True,
    text=True
)

# Parse results
validation = json.loads(result.stdout)

# Extract specific information
total_checks = validation["summary"]["total"]
passed_checks = validation["summary"]["passed"]
failed_checks = validation["summary"]["failed"]

print(f"Validation Results: {passed_checks}/{total_checks} passed")

# Check specific failures
if "git_metadata" in validation["checks"]:
    git_check = validation["checks"]["git_metadata"]
    if not git_check["enabled"]:
        print(f"❌ Git metadata check failed: {git_check['error']}")

# Exit with validation status
sys.exit(result.returncode)
```

### Sending Results to Monitoring

```python
import requests
import subprocess
import json

# Run validation
result = subprocess.run(
    ["datadog-validator", "validate",
     "--service", "my-service",
     "--envs", "production",
     "--output", "json"],
    capture_output=True,
    text=True
)

validation = json.loads(result.stdout)

# Send to monitoring system
requests.post(
    "https://monitoring.example.com/api/validation",
    json={
        "service": validation["service"],
        "timestamp": validation["timestamp"],
        "passed": validation["summary"]["passed"],
        "failed": validation["summary"]["failed"],
        "details": validation["checks"]
    }
)
```

---

## Scheduled Validation

### Cron Job (Periodic Runtime Validation)

```bash
# /etc/cron.d/datadog-validator
# Run every hour
0 * * * * /usr/local/bin/validate-all-services.sh

# /usr/local/bin/validate-all-services.sh
#!/bin/bash
set -e

export DD_API_KEY="your-api-key"
export DD_APP_KEY="your-app-key"

SERVICES=("service1" "service2" "service3")
ENVS=("production" "staging")

for service in "${SERVICES[@]}"; do
  echo "Validating $service..."
  datadog-validator validate \
    --service "$service" \
    --envs "${ENVS[@]}" \
    --output json > "/var/log/datadog-validator/$service.json"
done
```

### Kubernetes CronJob

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: datadog-validator
spec:
  schedule: "0 * * * *"  # Every hour
  jobTemplate:
    spec:
      template:
        spec:
          containers:
            - name: validator
              image: python:3.11-slim
              command:
                - sh
                - -c
                - |
                  pip install git+https://github.com/your-org/datadog-validator
                  datadog-validator validate \
                    --service my-service \
                    --envs production \
                    --output json
              env:
                - name: DD_API_KEY
                  valueFrom:
                    secretKeyRef:
                      name: datadog-credentials
                      key: api-key
                - name: DD_APP_KEY
                  valueFrom:
                    secretKeyRef:
                      name: datadog-credentials
                      key: app-key
          restartPolicy: OnFailure
```

---

## Best Practices

### 1. Validate Early and Often

**Good:**
```yaml
# GitHub Actions - validate on every PR
on:
  pull_request:
    branches: [main]
```

**Avoid:**
```yaml
# Only validating on main branch (problems caught too late)
on:
  push:
    branches: [main]
```

### 2. Separate Local and Runtime Validation

**Good:**
```yaml
# Fast local checks on every PR
validate-local:
  runs-on: ubuntu-latest
  steps:
    - run: datadog-validator check-config

# Slower runtime checks only after merge
validate-runtime:
  if: github.ref == 'refs/heads/main'
  steps:
    - run: datadog-validator validate --envs production
```

**Why:** Local checks are fast (<1s), runtime checks are slower (API calls). Run fast checks frequently, slow checks less often.

### 3. Store Validation Results

**Good:**
```yaml
- name: Upload validation results
  uses: actions/upload-artifact@v4
  with:
    name: validation-results
    path: validation.json
  if: always()  # Upload even if validation fails
```

**Why:** Historical validation data helps track configuration drift over time.

### 4. Clear Error Messages in CI

**Good:**
```bash
if ! datadog-validator check-config --service my-service --service-dir .; then
  echo "❌ Datadog validation failed"
  echo "Fix configuration issues before deploying"
  exit 1
fi
```

**Avoid:**
```bash
# Silent failure - hard to debug
datadog-validator check-config --service my-service --service-dir . > /dev/null
```

### 5. Protect Secrets

**Good:**
```yaml
env:
  DD_API_KEY: ${{ secrets.DD_API_KEY }}
  DD_APP_KEY: ${{ secrets.DD_APP_KEY }}
```

**Never:**
```yaml
# ❌ Never hardcode API keys
env:
  DD_API_KEY: "abc123..."
```

---

## Troubleshooting CI/CD

### Validation Passing Locally But Failing in CI

**Common causes:**
1. Different service directory paths
2. Missing environment variables
3. Different Python versions

**Debug:**
```yaml
- name: Debug environment
  run: |
    pwd
    ls -la
    python --version
    which datadog-validator
```

### API Validation Timing Out

**Solution:** Increase timeout or validate fewer environments

```yaml
- name: Validate with timeout
  timeout-minutes: 5
  run: |
    datadog-validator validate \
      --service my-service \
      --envs production  # Validate one env at a time
```

### Validator Not Found in CI

**Solution:** Ensure installation step completes

```yaml
- name: Verify installation
  run: |
    which datadog-validator || echo "Validator not installed"
    datadog-validator --version || echo "Validator not executable"
```

---

## Next Steps

- **Usage:** See [USER_GUIDE.md](./USER_GUIDE.md) for command examples
- **Architecture:** Understand system design in [ARCHITECTURE.md](./ARCHITECTURE.md)
- **Troubleshooting:** Debug issues with [TROUBLESHOOTING.md](./TROUBLESHOOTING.md)

---

**CI/CD is where validation matters most.** Catch configuration issues before they reach production.
