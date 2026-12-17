MROS := plugins/market-research-os/scripts/mros

.PHONY: setup lint test check demo validate-plugin all

setup:
	uv sync

lint:
	uv run ruff check .

test:
	uv run pytest -q

check:
	$(MROS) registry validate
	bash scripts/validate-skills.sh
	$(MROS) evals --static
	MROS_TODAY=2026-11-01 $(MROS) check examples/demo-synthetic

demo:
	uv run python scripts/build_demo.py
	MROS_TODAY=2026-11-01 $(MROS) check examples/demo-synthetic

validate-plugin:
	claude plugin validate plugins/market-research-os

all: lint test check
