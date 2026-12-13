import sys
import getopt
from typing import cast
from src.errors import AppError
from llm_sdk import Small_LLM_Model
from src.trie import Trie
from src.io import import_json, write_output, escape
from src.walk import Walk
from src.parameters import get_parameters, emit_number, emit_string
from src.types import FnDef, TestEntry


def prompt_question(fn: list[FnDef], user_question: str) -> str:
    """Build the prompt sent to the model: the function menu,
    the user question, and the JSON emission instructions."""
    menu: list[str] = [f'{f["name"]}: {f["description"]}' for f in fn]
    context = f'Available functions: \n{', \n'.join(menu)}\n\n'
    question = "Question: " + user_question
    helper = '\n\nCreate a json containing the prompt, the function name '\
             'and the parameters, where the parameters contain values '\
             'extracted from the question.\n'
    prompt = context + question + helper
    return prompt


def walk_fn_name(walk: Walk) -> str:
    """Emit the function name through a trie of allowed names
    and return the name the model selected."""
    maskName = Trie()
    for f in walk.fn:
        ids = walk.get_ids('"name": "' + f["name"] + '", ')
        maskName.add(ids)
    fname: str = walk.emit_tokens_trie(maskName)
    return fname.split('"')[3]


def walk_parameters(walk: Walk, selected_fn: str) -> None:
    """Emit the parameters block for the selected function:
    each parameter name, then its value (number or string)
    via the matching masked walk."""
    stateParams = Trie(walk.get_ids('"parameters": {'))
    walk.emit_tokens_trie(stateParams)
    stateParams.clear()
    n = len(walk.params)
    walk.params = list(get_parameters(walk.fn, selected_fn).items())
    for i, (pname, ptype) in enumerate(walk.params):
        stateParams.add(walk.get_ids(f'"{pname}": '))
        walk.emit_tokens_trie(stateParams)
        stateParams.clear()
        is_last: bool = i == n - 1
        match ptype:
            case "number":
                emit_number(walk, pname, i, is_last)
            case "string":
                emit_string(walk, pname, is_last)


def walk(fn: list[FnDef], p: TestEntry) -> str:
    """Run one prompt through the call-maybe machine
    and return its JSON fragment."""
    llm = Small_LLM_Model()
    w = Walk(prompt_question(fn, p["prompt"]), p["prompt"], fn, llm)
    prompt_ids = w.get_ids('{"prompt": ' + escape(w.user_prompt) + ', ')
    maskPrompt = Trie(prompt_ids)
    w.emit_tokens_trie(maskPrompt)
    selected_fn = walk_fn_name(w)
    walk_parameters(w, selected_fn)
    return w.get_result()


def fetch_args(args: list[str]) -> dict[str, str]:
    """Parse the long options --functions_definition, --input, --output
    into a path map, falling back to the default paths."""
    options: list[str] = ["functions_definition=", "input=", "output="]
    paths: dict[str, str] = {
        "functions_definition": "data/input/functions_definition.json",
        "input": "data/input/function_calling_tests.json",
        "output": "data/output/function_calls.json"
    }
    try:
        arguments, values = getopt.getopt(args, "", options)
    except getopt.GetoptError as e:
        raise AppError(f"usage: {e}") from e
    for arg, val in arguments:
        paths[arg.lstrip('-')] = val
    return paths


def main() -> None:
    """Parse args, load inputs, walk each prompt, write the output"""
    try:
        paths = fetch_args(sys.argv[1:])
        fn = cast(list[FnDef],
                  import_json(paths["functions_definition"], "fn_def"))
        prompts = cast(list[TestEntry],
                       import_json(paths["input"], "test_input"))
        result: str = "[\n"
        for i, p in enumerate(prompts):
            result += walk(fn, p)
            if i < len(prompts) - 1:
                result += "},\n"
            else:
                result += "}\n"
        result += "]"
        write_output(result, paths["output"])
    except AppError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"unexpected error: {e}", file=sys.stderr)
        sys.exit(1)
