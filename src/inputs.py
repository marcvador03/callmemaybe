import json


class InputFileError(Exception):
    """Raised when an input file is missing or invalid."""


def import_json(path: str) -> list[dict]:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        validate_fn_definition(data)
    except FileNotFoundError as e:
        raise InputFileError(f"input file not found: {path}") from e
    except json.JSONDecodeError as e:
        raise InputFileError(f"invalid JSON in {path} at line {e.lineno}: {e.msg}") from e
    return data


def validate_fn_definition(data: list[dict]):
    template: list = ["name", "description", "parameters", "returns"]
    for function in data:
        if list(function.keys()) != template:
            raise InputFileError(f"invalid JSON structure {list(function.keys())}")