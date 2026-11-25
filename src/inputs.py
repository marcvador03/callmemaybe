import json


class InputFileError(Exception):
    """Raised when an input file is missing or invalid."""


def import_json(path: str) -> None:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError as e:
        raise InputFileError(f"input file not found: {path}") from e
    except json.JSONDecodeError as e:
        raise InputFileError(f"invalid JSON in {path} at line {e.lineno}: {e.msg}") from e
    print(data)