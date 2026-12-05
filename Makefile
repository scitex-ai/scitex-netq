PYTHON ?= .venv/bin/python

.PHONY: help install test lint examples

help:
	@echo "make install | test | lint | examples"

install:
	python3 -m venv .venv
	.venv/bin/pip install -e ".[dev]"

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check src tests

examples:
	NETQ="$(abspath $(PYTHON)) -m scitex_netq" ./examples/00_run_all.sh
