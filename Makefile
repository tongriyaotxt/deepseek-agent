.PHONY: install test format lint typecheck pytest eval clean

install:
	pip install -e ".[dev]"

test:
	dta test

format:
	python -m black src tests

lint:
	python -m ruff check src tests

typecheck:
	python -m mypy src

pytest:
	python -m pytest tests -q

eval:
	dta eval

clean:
	python scripts/clean.py
