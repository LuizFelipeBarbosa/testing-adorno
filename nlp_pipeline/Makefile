.PHONY: install test test-cov test-quick pipeline clean

PYTHON ?= python
PYTEST ?= pytest

# -------------------------------------------------------------------
# Setup
# -------------------------------------------------------------------

install:
	pip install -r pipeline_requirements.txt

# -------------------------------------------------------------------
# Testing (run from repo root)
# -------------------------------------------------------------------

test:
	cd .. && $(PYTEST) tests/ -v --tb=short

test-cov:
	cd .. && $(PYTEST) tests/ -v --cov=nlp_pipeline --cov-report=term-missing --tb=short

test-quick:
	cd .. && $(PYTEST) tests/test_preprocess.py tests/test_rule_miner.py tests/test_schema.py -v --tb=short

# -------------------------------------------------------------------
# Cleanup
# -------------------------------------------------------------------

clean:
	rm -rf __pycache__ ../tests/__pycache__
	rm -rf .pytest_cache
	find . -name "*.pyc" -delete
