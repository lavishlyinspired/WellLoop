PY := .venv/bin/python

.PHONY: setup sample demo test report query clean

setup:
	uv venv --python 3.12 .venv
	uv pip install --python $(PY) -e ".[dev,mcp]"

sample:
	$(PY) scripts/build_sample.py --reset

demo: sample
	$(PY) -m uvicorn wellloop.api:app --host 127.0.0.1 --port 8000

test:
	$(PY) -m pytest

report:
	$(PY) scripts/graph_report.py

query:
	relate query --database examples/demo.rl --read-only --mode table "MATCH (n) RETURN labels(n) AS label, count(*) AS n ORDER BY n DESC"

clean:
	rm -rf .venv .pytest_cache
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
