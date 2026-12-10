install:
	uv pip install -r requirements.txt

run:
	uv run python3 src/pac-man.py config.json

debug:
	python3 -m pdb pac-man.py config.json

clean:
	rm -rf __pycache__ src/__pycache__ .mypy_cache .pytest_cache

lint:
	flake8 .
	mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs