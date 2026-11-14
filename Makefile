UV      = uv
PYTHON  = $(UV) run python
SRC     = src
ARGS    =  

.PHONY: all install run debug clean lint lint-strict

all: install lint

install:
	$(UV) sync

run:
	$(PYTHON) -m $(SRC) $(ARGS)

debug:
    PYTHONPATH=. $(PYTHON) -m pdb $(SRC)/__main__.py

clean:
	rm -rf __pycache__ .mypy_cache .pytest_cache
	find . -type d \( -name .venv -o -name .git \) -prune -o -type d -name __pycache__ -exec rm -rf {} +

lint:
	$(UV) run flake8 src/
	$(UV) run mypy --warn-return-any --warn-unused-ignores --ignore-missing-imports \
            --disallow-untyped-defs --check-untyped-defs src/

lint-strict:
	$(UV) run flake8 src/
	$(UV) run mypy --strict src/