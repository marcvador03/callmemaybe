import sys
import getopt
import signal
from src.errors import AppError, signal_handler
from llm_sdk import Small_LLM_Model
from src.trie import Trie
from src.io import import_json, write_output, escape
from src.walk import Walk
from src.parameters import get_parameters, emit_number, emit_string


def prompt_question(fn: list[dict], user_question: str) -> str:
    menu: list[str] = [f'{f["name"]}: {f["description"]}' for f in fn]
    context = f'Available functions: \n{', \n'.join(menu)}\n\n'
    question = "Question: " + user_question
    helper = '\n\nCreate a json containing the prompt, the function name '\
             'and the parameters, where the parameters contain values '\
             'extracted from the question.\n'
    prompt = context + question + helper
    return prompt


def walk_fn_name(walk: Walk) -> str:
    maskName = Trie()
    for f in walk.fn:
        ids = walk.get_ids('"name": "' + f["name"] + '", ')
        maskName.add(ids)
    fname: str = walk.emit_tokens_trie(maskName)
    return fname.split('"')[3]


def walk_parameters(walk: Walk, selected_fn: str) -> None:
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


def walk(fn: list[dict], p: dict) -> str:
    llm = Small_LLM_Model()
    w = Walk(prompt_question(fn, p["prompt"]), p["prompt"], fn, llm)
    prompt_ids = w.get_ids('{"prompt": ' + escape(w.user_prompt) + ', ')
    maskPrompt = Trie(prompt_ids)
    w.emit_tokens_trie(maskPrompt)
    selected_fn = walk_fn_name(w)
    walk_parameters(w, selected_fn)
    return w.get_result()


def fetch_args(args: list[str]) -> dict[str, str]:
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
    try:
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        paths = fetch_args(sys.argv[1:])
        fn = import_json(paths["functions_definition"], "fn_def")
        prompts = import_json(paths["input"], "test_input")
        result: str = "[\n"
        for i, p in enumerate(prompts):
            result += walk(fn, p)
            if i < len(prompts) - 1:
                result += "},\n"
            else:
                result += "}\n"
        result += "]"
        write_output(result, paths["output"])
    except KeyboardInterrupt:
        print("\n\n\n############Signal received"
              "quitting application#################\n\n",
              file=sys.stderr, flush=True)
        sys.exit(130)
    except AppError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"unexpected error: {e}", file=sys.stderr)
        sys.exit(1)
