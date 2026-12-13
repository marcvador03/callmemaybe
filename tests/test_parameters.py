import pytest
from src.errors import AppError
from src.menu import Menu
from src.parameters import emit_number, emit_string, get_parameters
from src.trie import Trie
from src.types import FnDef


def make_fn(name: str = "add",
            parameters: dict[str, dict[str, str]] | None = None) -> FnDef:
    return FnDef(name=name,
                 description=f"function {name}",
                 parameters=parameters or {},
                 returns="number")


class FakeWalk:
    """A model-free stand-in for Walk, recording what the emitters ask it."""

    def __init__(self, user_prompt: str) -> None:
        self.user_prompt = user_prompt
        self.encoded: list[str] = []
        self.tries: list[Trie] = []
        self.outputs: list[str] = []
        self.menus: list[Menu] = []
        self.vids: list[object] = []

    def get_ids(self, text: str | list[str]) -> list[int]:
        self.encoded.append(text)
        return [ord(c) for c in text] if isinstance(text, str) else []

    def emit_tokens_trie(self, state: Trie) -> str:
        self.tries.append(state)
        return ""

    def add_to_output(self, text: str) -> list[int]:
        self.outputs.append(text)
        return []

    def get_vids(self, text: str | list[str]) -> list[int]:
        self.vids.append(text)
        return [11, 12]

    def emit_tokens_menu(self, state: Menu) -> str:
        self.menus.append(state)
        return ""


def test_get_parameters_returns_names_and_types() -> None:
    fn = [make_fn(parameters={"a": {"type": "number"},
                              "b": {"type": "string"}})]
    assert get_parameters(fn, "add") == {"a": "number", "b": "string"}


def test_get_parameters_preserves_declaration_order() -> None:
    fn = [make_fn(parameters={"b": {"type": "string"},
                              "a": {"type": "number"}})]
    params = get_parameters(fn, "add")
    assert list(params) == ["b", "a"]


def test_get_parameters_can_be_empty() -> None:
    assert get_parameters([make_fn()], "add") == {}


def test_get_parameters_unknown_function_raises() -> None:
    with pytest.raises(AppError, match="unknown function"):
        get_parameters([make_fn("add")], "sub")


def test_emit_number_uses_first_candidate_with_comma() -> None:
    fake = FakeWalk("add 2 and 3")
    emit_number(fake, "left", 0, False)
    assert fake.encoded == ["2, "]
    assert fake.tries[0].allowed([]) == [ord("2")]


def test_emit_number_closes_brace_when_last() -> None:
    fake = FakeWalk("add 2 and 3")
    emit_number(fake, "left", 0, True)
    assert fake.encoded == ["2}"]


def test_emit_number_selects_by_position() -> None:
    fake = FakeWalk("add 2 and 3")
    emit_number(fake, "right", 1, False)
    assert fake.encoded == ["3, "]


def test_emit_number_reuses_last_candidate_beyond_position() -> None:
    fake = FakeWalk("add 2 and 3")
    emit_number(fake, "x", 9, False)
    assert fake.encoded == ["3, "]


def test_emit_number_extracts_negative() -> None:
    fake = FakeWalk("temp is -5 degrees")
    emit_number(fake, "t", 0, True)
    assert fake.encoded == ["-5}"]


def test_emit_number_extracts_decimal() -> None:
    fake = FakeWalk("pi is 3.14 approx")
    emit_number(fake, "p", 0, False)
    assert fake.encoded == ["3.14, "]


def test_emit_number_strips_thousands_separator() -> None:
    fake = FakeWalk("cost 1 000 euros")
    emit_number(fake, "c", 0, False)
    assert fake.encoded == ["1000, "]


def test_emit_number_without_number_raises() -> None:
    fake = FakeWalk("no digits here")
    with pytest.raises(AppError, match="no number in prompt"):
        emit_number(fake, "a", 0, False)


def test_emit_string_quoted_phrase_becomes_row() -> None:
    fake = FakeWalk("use 'hello' please")
    emit_string(fake, "s", False)
    assert fake.encoded == ['"hello", ']


def test_emit_string_closes_brace_when_last() -> None:
    fake = FakeWalk("use 'hello' please")
    emit_string(fake, "s", True)
    assert fake.encoded == ['"hello"}']


def test_emit_string_escapes_inner_double_quotes() -> None:
    fake = FakeWalk("use 'say \"hi\"' please")
    emit_string(fake, "s", False)
    assert fake.encoded == ['"say \\"hi\\"", ']


def test_emit_string_multiple_quotes_add_multiple_rows() -> None:
    fake = FakeWalk("use 'a' and 'b' now")
    emit_string(fake, "s", False)
    assert fake.encoded == ['"a", ', '"b", ']
    assert len(fake.tries) == 1


def test_emit_string_menu_path_without_quotes() -> None:
    fake = FakeWalk("compute the total")
    emit_string(fake, "s", False)
    assert fake.outputs == ['"']
    assert len(fake.menus) == 1
    assert fake.vids == ["compute the total", ['", ']]
    assert fake.menus[0].stoppers == [11, 12]