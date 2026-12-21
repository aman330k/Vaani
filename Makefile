PY := .venv/bin/python

.PHONY: setup run test
setup:
	python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
run:
	$(PY) -m vaani
test:
	$(PY) -m pytest -q
