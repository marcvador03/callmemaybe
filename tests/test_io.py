import json
from pathlib import Path
import pytest
from src.errors import AppError
from src.io import (escape, get_vocab_from_json, import_json,
                    validate_json_input, write_output)


def write_file(path: Path, text: str) -> str:
    path.write_text(text, encoding="utf-8")
    return str(path)


def make_fn_def() -> str:
    return json.dumps([{"name": "add",
                        "description": "adds numbers",
                        "parameters": {"a": {"type": "number"}},
                        "returns": "number"}])


def test_import_json_returns_fn_def(tmp_path: Path) -> None:
    path = write_file(tmp_path / "fns.json", make_fn_def())
    data = import_json(path, "fn_def")
    assert data[0]["name"] == "add"


def test_import_json_returns_test_input(tmp_path: Path) -> None:
    path = write_file(tmp_path / "tests.json", json.dumps([{"prompt": "hi"}]))
    data = import_json(path, "test_input")
    assert data[0]["prompt"] == "hi"


def test_import_json_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(AppError, match="not found"):
        import_json(str(tmp_path / "nope.json"), "test_input")


def test_import_json_invalid_json_raises_with_line(tmp_path: Path) -> None:
    path = write_file(tmp_path / "bad.json", "[\n{not json}")
    with pytest.raises(AppError, match="invalid JSON") as exc_info:
        import_json(path, "test_input")
    assert "line 2" in str(exc_info.value)


def test_import_json_not_utf8_raises(tmp_path: Path) -> None:
    binary = tmp_path / "bin.json"
    binary.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(AppError, match="UTF-8"):
        import_json(str(binary), "test_input")


def test_import_json_wrong_shape_raises(tmp_path: Path) -> None:
    path = write_file(tmp_path / "obj.json", json.dumps({"prompt": "x"}))
    with pytest.raises(AppError, match="array of objects"):
        import_json(path, "test_input")


def test_import_json_non_dict_entries_raise(tmp_path: Path) -> None:
    path = write_file(tmp_path / "ints.json", json.dumps([1, 2]))
    with pytest.raises(AppError, match="array of objects"):
        import_json(path, "test_input")


def test_import_json_missing_keys_raise(tmp_path: Path) -> None:
    path = write_file(tmp_path / "partial.json", json.dumps([{"name": "x"}]))
    with pytest.raises(AppError, match="missing keys"):
        import_json(path, "fn_def")


def test_import_json_empty_file_raises(tmp_path: Path) -> None:
    path = write_file(tmp_path / "empty.json", "[]")
    with pytest.raises(AppError, match="empty"):
        import_json(path, "test_input")


def test_import_json_unknown_type_raises(tmp_path: Path) -> None:
    path = write_file(tmp_path / "ok.json", json.dumps([{"prompt": "x"}]))
    with pytest.raises(AppError, match="invalid json input"):
        import_json(path, "whatever")


def test_write_output_writes_exact_content(tmp_path: Path) -> None:
    out = tmp_path / "out" / "result.json"
    write_output("hello", str(out))
    assert out.read_text(encoding="utf-8") == "hello"


def test_write_output_creates_parent_dirs(tmp_path: Path) -> None:
    out = tmp_path / "deep" / "nested" / "result.json"
    write_output("x", str(out))
    assert out.exists()


def test_write_output_leaves_no_tmp_file(tmp_path: Path) -> None:
    out = tmp_path / "out" / "result.json"
    write_output("x", str(out))
    assert list((tmp_path / "out").iterdir()) == [out]


def test_write_output_to_directory_raises_and_cleans(tmp_path: Path) -> None:
    target = tmp_path / "adir"
    target.mkdir()
    with pytest.raises(AppError, match="could not write"):
        write_output("x", str(target))
    assert not (tmp_path / "adir.tmp").exists()


def test_escape_quotes_the_string() -> None:
    assert escape("hi") == '"hi"'


def test_escape_escapes_inner_quotes() -> None:
    assert escape('say "hi"') == '"say \\"hi\\""'


def test_escape_escapes_newline() -> None:
    assert escape("line\nbreak") == '"line\\nbreak"'


def test_escape_handles_empty_string() -> None:
    assert escape("") == '""'


def test_get_vocab_from_json_returns_both_directions(tmp_path: Path) -> None:
    path = write_file(tmp_path / "vocab.json",
                      json.dumps({"hello": 5, "Ġworld": 9}))
    vocab, id_to_text = get_vocab_from_json(path)
    assert vocab == {"hello": 5, "Ġworld": 9}
    assert id_to_text == {5: "hello", 9: "Ġworld"}


def test_validate_json_input_raises_on_missing_keys() -> None:
    with pytest.raises(AppError, match="entry 0: missing keys"):
        validate_json_input([{"prompt": "x"}], ["name"])

