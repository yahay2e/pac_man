install:
	uv venv --clear
	source .venv/bin/activate
	. .venv/bin/activate && uv pip install -r requirements.txt

run:
	@. .venv/bin/activate && python3 pac-man.py config.json

debug:
	. .venv/bin/activate && python3 -m pdb pac-man.py config.json

clean:
	rm -rf __pycache__ src/__pycache__ .mypy_cache .pytest_cache

lint:
	. .venv/bin/activate && flake8 .
	. .venv/bin/activate && mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs