PYTHON := $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)

.PHONY: help verify verify-fast test check-docs figures conversations notebook clean

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z0-9_-]+:.*## / {printf "  %-14s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

verify: ## Run all verification checks (guards, SHA-256, docs, pytest, notebook)
	$(PYTHON) verify_all.py

verify-fast: ## Run fast verification checks (guards, SHA-256, docs)
	$(PYTHON) verify_all.py --fast

test: ## Run unit test suite
	$(PYTHON) -m pytest tests/ -q

check-docs: ## Verify numbers and quotes across all three prose documents
	$(PYTHON) check_article.py
	$(PYTHON) check_article.py article/full-version.md article/full-version-numbers.json
	$(PYTHON) check_article.py reports/findings.md reports/findings_numbers.json

figures: ## Regenerate article figures from stored reports/*.json
	$(PYTHON) article_figures.py

conversations: ## Regenerate critical conversations JSON, Markdown guide, and HTML explorer
	$(PYTHON) extract_critical_conversations.py

notebook: ## Execute testing-adorno.ipynb read-only without modifying the file
	$(PYTHON) -m jupyter nbconvert --to notebook --execute --stdout testing-adorno.ipynb >/dev/null

clean: ## Remove Python/pytest/ruff cache files (never removes reports or data)
	rm -rf .pytest_cache .ruff_cache
	find . -maxdepth 4 -type d -name "__pycache__" -not -path "./.venv/*" -exec rm -rf {} +
	find . -maxdepth 4 -type f \( -name "*.pyc" -o -name "*.pyo" \) -not -path "./.venv/*" -delete
