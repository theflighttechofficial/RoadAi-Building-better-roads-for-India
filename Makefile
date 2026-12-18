# BumpAhead one-command tasks. Each target calls scripts/tasks.py, which also works without make:
#     python scripts/tasks.py <target>      (Windows: py scripts\tasks.py <target>)

PY ?= python3
ifeq ($(OS),Windows_NT)
    PY := python
endif

.PHONY: setup demo test rebuild eval rehearsal zip clean

setup demo test rebuild eval rehearsal zip clean:
	$(PY) scripts/tasks.py $@
