import json
import os
import contextlib
from src.errors import AppError


def write_output(text: str, path: str) -> None:
    """Atomically write text to path (tmp file then rename),creating
    the parent directory, so a crash never leaves a half-written output."""
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except PermissionError as e:
        raise AppError(f"no write permission for {path}") from e
    except OSError as e:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise AppError(f"could not write {path}: {e}") from e


def import_json(path: str, type: str) -> list[dict[str, object]]:
    """Load a JSON input file, validate its structure by type
    ("fn_def" or "test_input"), and convert every failure into an AppError"""
    try:
        filename = os.path.basename(path)
        with open(path, encoding="utf-8") as f:
            data: list[dict[str, object]] = json.load(f)
        if type == "fn_def":
            validate_json_input(data, ["name", "description",
                                       "parameters", "returns"])
        elif type == "test_input":
            validate_json_input(data, ["prompt"])
        else:
            raise AppError(f"invalid json input filename: {filename}")
        if not data:
            raise AppError(f"{path}: file is empty")
    except FileNotFoundError as e:
        raise AppError(f"input file not found: {path}") from e
    except json.JSONDecodeError as e:
        raise AppError(f"invalid JSON in {path} at line {e.lineno}: \
                             {e.msg}") from e
    except OSError as e:
        raise AppError(f"cannot read {path}: {e.strerror}") from e
    except UnicodeDecodeError as e:
        raise AppError(f"file {path} is not valid UTF-8") from e
    return data


def validate_json_input(data: list[dict[str, object]],
                        template: list[str]) -> None:
    """Check that data is a list of dicts and every entry has the
    template keys; raise AppError naming the first bad entry."""
    if not isinstance(data, list) \
            or not all(isinstance(o, dict) for o in data):
        raise AppError("expected a JSON array of objects")
    for i, entry in enumerate(data):
        missing = set(template) - entry.keys()
        if missing:
            raise AppError(f"entry {i}: missing keys {sorted(missing)}")


def get_vocab_from_json(path: str) -> tuple[dict[str, int], dict[int, str]]:
    """Load the vocabulary file and return the
    text-to-id map plus its id-to-text inverse."""
    vocab: dict[str, int] = json.load(open(path))
    id_to_text = {tid: text for text, tid in vocab.items()}
    return vocab, id_to_text


def escape(text: str) -> str:
    """Serialize a string with the one JSON serializer
    used in the pipeline (quotes included)."""
    return json.dumps(text)
