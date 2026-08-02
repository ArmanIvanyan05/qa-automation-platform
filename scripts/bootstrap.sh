#!/usr/bin/env sh
set -eu
test -d .venv || python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev,postgres]'
.venv/bin/python -m alembic upgrade head
