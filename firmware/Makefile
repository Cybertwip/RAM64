PYTHON ?= python3
DIAMOND ?= $(abspath ../../Diamond)
export DIAMOND
export PYTHONDONTWRITEBYTECODE := 1

.PHONY: all test
all:
	$(PYTHON) build.py

test: all
	$(PYTHON) tests/check.py
