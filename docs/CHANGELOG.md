# Changelog

All notable changes to Datadog Validator are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added
- Comprehensive documentation suite (README, USER_GUIDE, ARCHITECTURE, INTEGRATION, TROUBLESHOOTING, CONTRIBUTING)
- Document-Driven Development (DDD) applied to align code with specifications
- Validation-only approach documented (separate fixer tool planned)

### Changed
- README simplified to overview with links to detailed documentation
- AGENTS.md updated to align with amplifier workspace pattern

---

## [0.1.0] - Initial Release

### Added

#### Local Configuration Validation
- **Dockerfile validator** - Git metadata and hardcoded variable checks
- **Helm chart validator** - Datadog label validation
- **Dependencies validator** - Python and Go library checks
- **Service inference validator** - Deprecated pattern detection

#### Runtime Telemetry Validation
- **Datadog API client** - Runtime metrics, logs, error tracking, APM traces
- **Multi-environment support** - Validate dev, staging, production simultaneously

#### Output Formats
- **Terminal format** - Human-readable with colors and status indicators
- **JSON format** - Machine-readable for automation and CI/CD

#### CLI Commands
- `check-config` - Validate local configuration files (no API required)
- `validate` - Validate runtime telemetry via Datadog API

#### Core Features
- Exit code 0 for pass, 1 for fail (CI/CD integration)
- Pure code implementation (no AI, deterministic validation)
- Fast local checks (<1 second typical)
- Clear, actionable error messages
- Support for Python and Go services

### Testing
- Unit tests for all validators
- Integration tests for CLI commands
- Test fixtures for good and bad configurations
- 22 passing tests in initial release

### Real-World Validation
- Tested against `communicator` service: 77.8% pass rate (7/9 checks)
- Tested against `webhooks` service: 44.4% pass rate (4/9 checks)
- Successfully identified multiple generations of Datadog configuration patterns

### Documentation
- README with quick start guide
- AGENTS.md with AI assistant guidance
- VALIDATION_FINDINGS.md with real service validation results

---

## Version History

### Version Numbering

This project follows [Semantic Versioning](https://semver.org/):

- **MAJOR version** - Incompatible API changes
- **MINOR version** - New functionality, backwards compatible
- **PATCH version** - Bug fixes, backwards compatible

### Release Notes Format

Each release documents:
- **Added** - New features
- **Changed** - Changes to existing functionality
- **Deprecated** - Features that will be removed in future releases
- **Removed** - Features removed in this release
- **Fixed** - Bug fixes
- **Security** - Security vulnerability fixes

---

## Future Roadmap

### Planned Features

**Note:** This roadmap is subject to change based on user feedback and priorities.

#### Additional Validators
- Service mesh configuration (Istio, Linkerd)
- Container orchestration patterns (Kubernetes annotations)
- Log shipping configuration
- Custom metrics validation
- Continuous profiler setup
- Database monitoring integration

#### Enhanced API Validation
- Custom dashboard validation
- Monitor and alert configuration checks
- SLO validation
- Incident detection validation

#### Additional Output Formats
- HTML report generation
- YAML format for configuration tools
- CSV export for reporting
- Webhook notifications

#### Tooling Improvements
- Configuration auto-fixer (separate AI-enhanced tool)
- Interactive validation mode
- Validation history tracking
- Diff mode (compare before/after changes)

#### Language Support
- Node.js validation
- Java validation
- Ruby validation
- PHP validation

---

## Migration Guides

### Upgrading from 0.x to 1.0

**Breaking changes:** None yet (pre-1.0 releases)

When version 1.0 is released, this section will document:
- API changes
- Configuration changes
- Migration steps
- Deprecation timeline

---

## Deprecation Policy

### Minor Version Deprecations

Features deprecated in minor versions (e.g., 1.1.0) will be supported for at least two more minor releases (e.g., until 1.3.0).

**Example timeline:**
- v1.1.0 - Feature X deprecated (warning added)
- v1.2.0 - Feature X still supported (warning remains)
- v1.3.0 - Feature X removed

### Major Version Deprecations

Features deprecated in major version N will be removed in major version N+1.

**Example timeline:**
- v1.0.0 - Feature Y deprecated
- v2.0.0 - Feature Y removed

---

## Historical Context

### Why This Tool Exists

**The Problem:**
Datadog telemetry configuration evolves across "generations"—patterns from 2 years ago are now deprecated. Services accumulate configuration drift, missing features, and outdated instrumentation. Manual verification is time-consuming and error-prone.

**The Solution:**
Automated validation that detects multiple generations of Datadog configuration patterns, identifies missing or deprecated instrumentation, and provides actionable guidance—all without modifying files.

### Design Evolution

**Initial Prototype:**
- Basic Dockerfile validation
- Single environment support
- Terminal output only

**Current State:**
- Multiple validators (Dockerfile, Helm, Dependencies, Service Inference)
- Multi-environment API validation
- JSON output for automation
- Clear exit codes for CI/CD
- Comprehensive test suite

**Future Direction:**
- Additional validators for more configuration aspects
- Separate AI-enhanced fixer tool
- Historical validation tracking
- Integration with more CI/CD platforms

---

## Related Projects

### Complementary Tools

**Datadog Configuration Fixer** (Planned)
- AI-enhanced tool to automatically fix configuration issues
- Consumes datadog-validator JSON output
- Human-in-the-loop approval process
- Separate repository for clear separation of concerns

**Datadog Configuration Generator** (Potential)
- Generate initial Datadog configuration for new services
- Template-based approach with best practices
- Integration with service scaffolding tools

---

## Acknowledgments

### Contributors

Thank you to all contributors who have helped build and improve Datadog Validator.

### Inspiration

This tool was inspired by:
- Real-world pain of maintaining Datadog configuration across many services
- The need for automated validation in CI/CD pipelines
- Amplifier's philosophy of ruthless simplicity and pure code solutions

### Built With

- **Python 3.11+** - Core language
- **click** - CLI framework
- **requests** - HTTP client for Datadog API
- **PyYAML** - YAML parsing
- **pytest** - Testing framework
- **ruff** - Linting and formatting

---

## Support

### Getting Help

- **Documentation:** See [docs/](./README.md) directory
- **Issues:** Report bugs via GitHub Issues
- **Discussions:** Ask questions in GitHub Discussions

### Reporting Security Issues

If you discover a security vulnerability, please email security@example.com instead of using the public issue tracker.

---

## License

Copyright (c) 2025 Your Organization

[License details to be added]

---

**Note:** This changelog will be updated with each release. Check GitHub releases for the latest version information.
