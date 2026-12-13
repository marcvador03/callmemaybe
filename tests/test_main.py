import pytest
from src.errors import AppError
from src.main import fetch_args, prompt_question
from src.types import FnDef


def make_fn(name: str = "add") -> FnDef:
    return FnDef(name=name,
                 description=f"function {name}",
                 parameters={"a": {"type": "number"}},
                 returns="number")


def test_fetch_args_returns_defaults() -> None:
    paths = fetch_args([])
    assert paths == {
        "functions_definition": "data/input/functions_definition.json",
        "input": "data/input/function_calling_tests.json",
        "output": "data/output/function_calls.json",
    }


def test_fetch_args_overrides_all_paths() -> None:
    paths = fetch_args(["--functions_definition=f.json",
                        "--input=i.json",
                        "--output=o.json"])
    assert paths == {"functions_definition": "f.json",
                     "input": "i.json",
                     "output": "o.json"}


def test_fetch_args_keeps_defaults_for_unset_flags() -> None:
    paths = fetch_args(["--output=o.json"])
    assert paths["output"] == "o.json"
    assert paths["input"] == "data/input/function_calling_tests.json"


def test_fetch_args_last_flag_wins() -> None:
    paths = fetch_args(["--input=a.json", "--input=b.json"])
    assert paths["input"] == "b.json"


def test_fetch_args_rejects_unknown_flag() -> None:
    with pytest.raises(AppError, match="usage"):
        fetch_args(["--bogus=1"])


def test_fetch_args_rejects_flag_without_value() -> None:
    with pytest.raises(AppError, match="usage"):
        fetch_args(["--input"])


def test_prompt_question_lists_every_function() -> None:
    fn = [make_fn("add"), make_fn("sub")]
    prompt = prompt_question(fn, "what is 2 - 1?")
    assert "add" in prompt
    assert "sub" in prompt
    assert "function add" in prompt
    assert "function sub" in prompt


def test_prompt_question_contains_the_question() -> None:
    prompt = prompt_question([make_fn()], "what time is it?")
    assert "Question: what time is it?" in prompt


def test_prompt_question_contains_json_instruction() -> None:
    prompt = prompt_question([make_fn()], "any question")
    assert "Create a json" in prompt

