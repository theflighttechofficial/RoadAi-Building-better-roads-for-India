#!/usr/bin/env sh
# Build dist/bumpahead-submission.zip. Same as `make zip`; see scripts/package_zip.py.
set -e
cd "$(dirname "$0")/.."
PY=python3
command -v "$PY" >/dev/null 2>&1 || PY=python
exec "$PY" scripts/package_zip.py "$@"
