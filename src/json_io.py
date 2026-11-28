import json
import os


class InputFileError(Exception):
    """Raised when an input file is missing or invalid."""


def output_json(data: list[dict], path: str) -> None:
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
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
        filename = os.path.basename(path)
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if filename == "functions_definition.json":
            validate_json_input(data, ["name", "description", "parameters", "returns"])
        elif filename == "function_calling_tests.json":
            validate_json_input(data, ["prompt"])
        else:
            raise InputFileError(f"invalid json input filename: {filename}")
    except FileNotFoundError as e:
        raise InputFileError(f"input file not found: {path}") from e
    except json.JSONDecodeError as e:
        raise InputFileError(f"invalid JSON in {path} at line {e.lineno}: {e.msg}") from e
    return data


def validate_json_input(data: list[dict], template: list):
    for function in data:
        if list(function.keys()) != template:
            raise InputFileError(f"invalid JSON structure {list(function.keys())}")