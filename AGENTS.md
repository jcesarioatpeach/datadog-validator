# AI Assistant Guidance

This file provides guidance to AI assistants when working with code in this repository.

---

## Project Context

**Datadog Validator** is a standalone pure-code validation tool for auditing Datadog telemetry configuration. It is developed as a git submodule within the amplifier workspace following the workspace pattern for independent version control and documentation.

**Key characteristics:**
- **Pure code** - No AI, no LLMs, deterministic validation logic only
- **Validation only** - Reports issues with actionable guidance, never modifies files
- **Standalone** - Independent repository with its own version control
- **Well-documented** - Comprehensive documentation in `docs/` directory

---

## Documentation-Driven Workflow

This project follows **Document-Driven Development (DDD)**:
1. Documentation describes the ideal state (specification)
2. Code implements what documentation describes
3. Documentation is the source of truth

**When making changes:**
1. **Start with docs** - Update relevant documentation first
2. **Then code** - Align code to match updated documentation
3. **Verify consistency** - Ensure no conflicting information (context poisoning)

---

## Core Documentation

### For Users
- **[docs/README.md](./docs/README.md)** - Overview and quick start
- **[docs/USER_GUIDE.md](./docs/USER_GUIDE.md)** - Complete usage guide with examples
- **[docs/INTEGRATION.md](./docs/INTEGRATION.md)** - CI/CD integration patterns
- **[docs/TROUBLESHOOTING.md](./docs/TROUBLESHOOTING.md)** - Common issues and solutions

### For Developers
- **[docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md)** - System design, bricks and studs
- **[docs/CONTRIBUTING.md](./docs/CONTRIBUTING.md)** - How to add validators and extend
- **[docs/CHANGELOG.md](./docs/CHANGELOG.md)** - Version history

**Always consult these documents before making changes.** They define the specification.

---

## Core Principles

### 1. Ruthless Simplicity
- Minimal abstractions
- Standard library preferred over external dependencies
- Clear over clever
- Each validator <100 lines

### 2. Validation Only (Never Modify)
- Read-only operations
- Report issues with actionable guidance
- Separate fixer tool handles corrections

### 3. Pure Code (No AI Enhancement)
- Deterministic validation logic
- No LLM-based analysis
- Reliable, trustworthy results
- Fast (<1s for local checks)

### 4. Modular Design (Bricks & Studs)
- Each validator is independently regeneratable
- Clear interfaces (studs) between modules (bricks)
- Standard `FeatureCheckResult` contract
- Adding validators doesn't touch existing code

---

## Architecture Overview

**Two-layer validation:**
1. **Local config checks** - Scan files (Dockerfile, Helm, dependencies)
2. **API verification** - Query Datadog API for runtime telemetry

**Modular bricks:**
- **Validators** (`src/datadog_validator/validators/`) - Local file validation
- **API Client** (`src/datadog_validator/api_client.py`) - Runtime telemetry checks
- **Formatters** (`src/datadog_validator/output/`) - Terminal and JSON output
- **CLI** (`src/datadog_validator/cli.py`) - Command orchestration

**Standard interface:**
```python
def validate_X(service_dir: str) -> dict[str, FeatureCheckResult]:
    """
    Args:
        service_dir: Absolute path to service root

    Returns:
        Dictionary mapping check names to results
    """
```

See [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) for complete system design.

---

## Development Workflow

### Before Making Changes

1. **Read relevant documentation:**
   - [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) for design patterns
   - [docs/CONTRIBUTING.md](./docs/CONTRIBUTING.md) for development guide

2. **Check existing code:**
   - Look at existing validators for patterns
   - Review tests for expected behavior

3. **Verify scope:**
   - Does this align with validation-only principle?
   - Is this appropriate for pure-code approach?

### Making Changes

1. **Update documentation first** (if changing behavior)
2. **Implement code** to match documentation
3. **Add tests** for new functionality
4. **Verify:**
   ```bash
   make check  # Linting and formatting
   make test   # Run test suite
   ```

### Common Tasks

**Adding a new validator:**
1. Create `src/datadog_validator/validators/my_check.py`
2. Implement function: `def validate_my_check(service_dir: str) -> dict[str, FeatureCheckResult]`
3. Add tests in `tests/test_my_check_validator.py`
4. Update CLI to call validator
5. Document in [docs/USER_GUIDE.md](./docs/USER_GUIDE.md)

**Adding API validation check:**
1. Add method to `DatadogAPIClient` class
2. Return `FeatureCheckResult` with clear details
3. Add tests with mocked responses
4. Document in [docs/USER_GUIDE.md](./docs/USER_GUIDE.md)

See [docs/CONTRIBUTING.md](./docs/CONTRIBUTING.md) for detailed examples.

---

## Testing Strategy

### Unit Tests (60%)
- Individual validator functions
- Mock API responses
- Test success and failure cases
- Fast (<1s total)

### Integration Tests (30%)
- CLI commands end-to-end
- Real service directories (test fixtures)
- Output format validation

### Manual Testing (10%)
- Run against real services (communicator, webhooks)
- Verify documentation accuracy
- Test error message clarity

```bash
# Run all tests
make test

# Run specific test
uv run pytest tests/test_dockerfile_validator.py::test_success -v

# Run with coverage
uv run pytest --cov=datadog_validator tests/
```

---

## Code Style

```bash
# Format code
ruff format .

# Lint code
ruff check .

# Auto-fix issues
ruff check --fix .
```

**Guidelines:**
- Python 3.11+ with type hints
- Line length: 120 characters
- Docstrings for all public functions
- Type annotations required

---

## Important Patterns

### FeatureCheckResult Structure

```python
from dataclasses import dataclass
from datetime import datetime

@dataclass
class FeatureCheckResult:
    enabled: bool                    # Is feature configured?
    details: str                     # Human-readable explanation
    last_seen: datetime | None       # When seen (API checks only)
    metrics_found: list[str] | None  # Metrics found (API checks)
    error: str | None                # Actionable fix guidance
```

### Actionable Error Messages

✅ **Good:**
```python
FeatureCheckResult(
    enabled=False,
    details="Missing DD_GIT_REPOSITORY_URL in Dockerfile",
    error="Add DD_GIT_REPOSITORY_URL to Dockerfile with git repository URL"
)
```

❌ **Bad:**
```python
FeatureCheckResult(
    enabled=False,
    details="Git metadata check failed"  # No actionable guidance
)
```

### File Checking Pattern

```python
def validate_dockerfile(service_dir: str) -> dict[str, FeatureCheckResult]:
    dockerfile_path = Path(service_dir) / "Dockerfile"

    # Always check existence first
    if not dockerfile_path.exists():
        return {
            "git_metadata": FeatureCheckResult(
                enabled=False,
                details="Dockerfile not found",
                error="Create Dockerfile with DD_GIT_* variables"
            )
        }

    # Then read and validate
    content = dockerfile_path.read_text()
    # ... validation logic ...
```

---

## Amplifier Workspace Pattern

This project follows the amplifier workspace pattern:

1. **Independent versioning** - Own git repository as submodule
2. **Persistent context** - This AGENTS.md provides project-specific guidance
3. **Standalone operation** - Can be developed/tested independently
4. **Clear boundaries** - Doesn't depend on parent workspace code

**Working with submodules:**
```bash
# Update submodule
cd datadog-validator
git pull origin main

# Make changes
# ... edit files ...

# Commit within submodule
git add .
git commit -m "Add new validator"
git push origin main

# Update parent workspace reference
cd ..
git add datadog-validator
git commit -m "Update datadog-validator submodule"
```

---

## Design Decisions

See `ai_working/ddd/plan.md` (in parent workspace) for comprehensive design rationale.

**Key decisions:**
1. **Validation-only** - No auto-fix (separate tool planned)
2. **Pure code** - No AI enhancement needed
3. **Standalone submodule** - Independent versioning
4. **Python + Go support** - Current scope
5. **API documentation-driven** - Specs before implementation

---

## Common Questions

### "Should I add AI/LLM analysis here?"
**No.** This is a pure-code project. Reliability and determinism are requirements.

### "Should the validator fix issues automatically?"
**No.** Validation only. A separate AI-enhanced fixer tool is planned.

### "Can I add complexity to make it more flexible?"
**No.** Follow ruthless simplicity. Start minimal, grow only as needed.

### "Should I add support for language X?"
Check with maintainers first. Current scope is Python and Go.

---

## When to Update This File

Update AGENTS.md when:
- Adding new core principles or patterns
- Changing development workflow
- Adding new documentation files
- Changing project structure

**Don't document:**
- Detailed API endpoints (goes in docs/ARCHITECTURE.md)
- Usage examples (goes in docs/USER_GUIDE.md)
- Troubleshooting (goes in docs/TROUBLESHOOTING.md)

---

## Related Context

**Parent workspace:**
- `amplifier/AGENTS.md` - General amplifier guidance
- `amplifier/WORKSPACE_PATTERN.md` - Submodule pattern explanation
- `amplifier/docs/document_driven_development/` - DDD methodology

---

## Remember

1. **Documentation is specification** - Update docs first, then code
2. **Pure code only** - No AI, no LLMs, deterministic logic
3. **Validation only** - Never modify files
4. **Ruthless simplicity** - Keep it minimal and clear
5. **Test thoroughly** - Every validator needs tests
6. **Actionable errors** - Help users fix issues

---

**Questions?** See comprehensive documentation in [docs/](./docs/) directory.
