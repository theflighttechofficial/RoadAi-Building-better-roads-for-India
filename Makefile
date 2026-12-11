# BumpAhead — one-command tasks. On Windows without make, run the commands after each target by hand
# (use .venv\Scripts\ instead of .venv/bin/).

PY ?= python3
VENV := .venv
ifeq ($(OS),Windows_NT)
    BIN := $(VENV)/Scripts
else
    BIN := $(VENV)/bin
endif

.PHONY: setup demo test rebuild eval zip clean

setup:
	$(PY) -m venv $(VENV)
	$(BIN)/python -m pip install --upgrade pip
	$(BIN)/python -m pip install -e ".[dev,eval]"

demo:
	$(BIN)/bumpahead demo

test:
	$(BIN)/python -m pytest -q

rebuild:
	$(BIN)/bumpahead rebuild

eval:
	$(BIN)/bumpahead eval all

zip:
	bash scripts/package_zip.sh

clean:
	rm -rf dist build *.egg-info .pytest_cache .ruff_cache
