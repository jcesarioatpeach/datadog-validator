.PHONY: help install test pytest check lint format clean docs

help:
	@echo "Available targets:"
	@echo "  make install    - Install dependencies with uv"
	@echo "  make test       - Run tests with pytest"
	@echo "  make pytest     - Alias for 'make test'"
	@echo "  make check      - Run linting and formatting checks"
	@echo "  make lint       - Run ruff linter"
	@echo "  make format     - Format code with ruff"
	@echo "  make docs       - Verify documentation exists"
	@echo "  make clean      - Clean build artifacts"

install:
	uv sync

test:
	uv run pytest tests/ -v

pytest: test

check: lint format-check
	@echo "✓ All checks passed"

lint:
	uv run ruff check src/ tests/

format:
	uv run ruff format src/ tests/

format-check:
	uv run ruff format --check src/ tests/

docs:
	@echo "Checking documentation..."
	@test -f docs/README.md || (echo "Missing docs/README.md" && exit 1)
	@test -f docs/USER_GUIDE.md || (echo "Missing docs/USER_GUIDE.md" && exit 1)
	@test -f docs/ARCHITECTURE.md || (echo "Missing docs/ARCHITECTURE.md" && exit 1)
	@echo "✓ Documentation files present"

clean:
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage
	rm -rf .mypy_cache
	rm -rf .ruff_cache
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
