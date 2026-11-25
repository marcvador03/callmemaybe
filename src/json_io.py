import json
import os


class InputFileError(Exception):
    """Raised when an input file is missing or invalid."""


def output_json(data: str, path: str) -> None:
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(data)
    except PermissionError:
        raise PermissionError(f"no write permission for {path}")
    except FileNotFoundError:
        raise FileNotFoundError(f"directory does not exist for {path}")
    except OSError as e:
        raise OSError(f"could not write {path}: {e}")
    except TypeError as e:
        raise TypeError(f"results contain non-serializable data: {e}")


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