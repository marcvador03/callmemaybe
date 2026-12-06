import json
import os


class InputFileError(Exception):
    """Raised when an input file is missing or invalid."""


def write_output(text: str, path: str) -> None:
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
    except PermissionError as e:
        raise InputFileError(f"no write permission for {path}") from e
    except OSError as e:
        raise InputFileError(f"could not write {path}: {e}") from e


def import_json(path: str) -> list[dict]:
    try:
        filename = os.path.basename(path)
        with open(path, encoding="utf-8") as f:
            data: list[dict] = json.load(f)
        if filename == "functions_definition.json":
            validate_json_input(data, ["name", "description",
                                       "parameters", "returns"])
        elif filename == "function_calling_tests.json":
            validate_json_input(data, ["prompt"])
        else:
            raise InputFileError(f"invalid json input filename: {filename}")
    except FileNotFoundError as e:
        raise InputFileError(f"input file not found: {path}") from e
    except json.JSONDecodeError as e:
        raise InputFileError(f"invalid JSON in {path} at line {e.lineno}: \
                             {e.msg}") from e
    return data


def validate_json_input(data: list[dict], template: list) -> None:
    for function in data:
        if list(function.keys()) != template:
            raise InputFileError(
                f"invalid JSON structure {list(function.keys())}")


def get_vocab_from_json(path: str) -> tuple[dict[str, int], dict[int, str]]:
    vocab: dict[str, int] = json.load(open(path))
    id_to_text = {tid: text for text, tid in vocab.items()}
    return vocab, id_to_text


def escape(input: str) -> str:
    return json.dumps(input)
