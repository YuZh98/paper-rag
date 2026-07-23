.PHONY: install install-ml install-eval test test-integration lint typecheck format coverage clean

install:
	python -m venv .venv
	. .venv/bin/activate && pip install -r requirements.txt -r requirements-dev.txt
	. .venv/bin/activate && pip install -e .
	. .venv/bin/activate && pre-commit install

install-ml:
	. .venv/bin/activate && pip install -r requirements-ml.txt

install-eval:
	. .venv/bin/activate && pip install -r requirements-eval.txt

test:
	. .venv/bin/activate && pytest -m "not integration" tests/ -q
	. .venv/bin/activate && pytest -m "not integration" -W error::DeprecationWarning tests/ -q

test-integration:
	. .venv/bin/activate && pytest -m integration tests/ -q

lint:
	. .venv/bin/activate && ruff check .

typecheck:
	. .venv/bin/activate && pyright .

format:
	. .venv/bin/activate && ruff format .

coverage:
	. .venv/bin/activate && pytest -m "not integration" --cov=src --cov-report=term-missing -q
	. .venv/bin/activate && coverage report

clean:
	rm -rf .venv .pytest_cache .ruff_cache .coverage htmlcov __pycache__
	find . -type d -name __pycache__ -exec rm -rf {} +
