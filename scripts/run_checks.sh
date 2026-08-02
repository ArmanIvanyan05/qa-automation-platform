#!/usr/bin/env sh
set -eu
ruff format --check .
ruff check .
mypy app
pytest --cov=app --cov-report=term-missing --cov-fail-under=85
