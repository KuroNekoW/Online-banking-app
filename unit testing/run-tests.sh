#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
test -f .venv/bin/python || python3 -m venv .venv
.venv/bin/python -m pip install -q -r requirements.txt
.venv/bin/python run.py "$@"