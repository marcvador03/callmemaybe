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
    $(PYTHON) -m pdb $(SRC)/__main__.py

clean:
    rm -rf __pycache__ .mypy_cache .pytest_cache .ruff_cache
    find . -type d -name "__pycache__" -exec rm -rf {} +

lint:
    flake8 .
    mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports \
          --disallow-untyped-defs --check-untyped-defs

lint-strict:
    flake8 .
    mypy . --strict