.PHONY: install run debug clean lint lint-strict

MAP ?= maps/easy_01_linear_path.txt

install:
	uv sync

run:
	uv run python src/main.py "$(MAP)"

debug:
	uv run python -m pdb src/main.py "$(MAP)"

clean:
	find . -type d \( -name .venv -o -name venv -o -name .git \) -prune -o \
		-type d \( -name __pycache__ -o -name .mypy_cache -o -name .pytest_cache \) \
		-exec rm -rf {} +

lint:
	uv run flake8 .
	uv run mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	uv run flake8 .
	uv run mypy . --strict

