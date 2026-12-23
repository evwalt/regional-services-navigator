#!/usr/bin/env bash
# Install dependencies, then download the documents and the embedding model.
set -euo pipefail
cd "$(dirname "$0")/.."
"${PYTHON:-python3.12}" -m venv .venv
.venv/bin/pip install -q --only-binary=:all: -r agents/requirements.txt -r warehouse/requirements.txt
.venv/bin/python agents/scripts/fetch_model.py
.venv/bin/python agents/scripts/fetch_sources.py
(cd api && npm ci && npm run build)
(cd web && npm ci)
