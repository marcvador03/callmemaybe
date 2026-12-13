import json
import os
import contextlib
from pydantic import ValidationError
from src.errors import AppError
from src.types import FnDef, TestEntry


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
        if type not in ("fn_def", "test_input"):
            raise AppError(f"invalid json input filename: {filename}")
        if not isinstance(data, list) \
                or not all(isinstance(o, dict) for o in data):
            raise AppError("expected a JSON array of objects")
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


def load_fn_defs(path: str) -> list[FnDef]:
    """Load the functions definition file and validate
        every function against the FnDef model."""
    data = import_json(path, "fn_def")
    fns: list[FnDef] = []
    for i, entry in enumerate(data):
        try:
            fns.append(FnDef.model_validate(entry))
        except ValidationError as e:
            err = e.errors()[0]
            raise AppError(f"entry {i}: {err['loc'][0]}: {err['msg']}") from e
    return fns


def load_test_entries(path: str) -> list[TestEntry]:
    """Load the prompts file and validate
        every entry against the TestEntry model."""
    data = import_json(path, "test_input")
    entries: list[TestEntry] = []
    for i, entry in enumerate(data):
        try:
            entries.append(TestEntry.model_validate(entry))
        except ValidationError as e:
            err = e.errors()[0]
            raise AppError(f"entry {i}: {err['loc'][0]}: {err['msg']}") from e
    return entries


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
