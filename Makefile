.DEFAULT_GOAL := help
PYTHON ?= python
IMAGE ?= stackwarden:local

.PHONY: help install format lint typecheck test test-integration check image clean

help:
	@echo "make install           install the package, dev tools and git hooks"
	@echo "make format            rewrite files to match the formatter and fix lint"
	@echo "make lint              check formatting and lint rules"
	@echo "make typecheck         run mypy in strict mode"
	@echo "make test              run unit tests with the coverage gate"
	@echo "make test-integration  run tests that need a Docker daemon"
	@echo "make check             lint, typecheck and test; run before every commit"
	@echo "make image             build the container image"
	@echo "make clean             remove caches and build output"

install:
	$(PYTHON) -m pip install -e ".[dev]"
	$(PYTHON) -m pre_commit install

format:
	$(PYTHON) -m ruff format .
	$(PYTHON) -m ruff check --fix .

lint:
	$(PYTHON) -m ruff format --check .
	$(PYTHON) -m ruff check .

typecheck:
	$(PYTHON) -m mypy

test:
	$(PYTHON) -m pytest --cov

test-integration:
	$(PYTHON) -m pytest -m integration

check: lint typecheck test

image:
	docker build --tag $(IMAGE) .

clean:
	rm -rf .coverage .mypy_cache .pytest_cache .ruff_cache build dist
	find . -name __pycache__ -type d -not -path "./.venv/*" -exec rm -rf {} +
