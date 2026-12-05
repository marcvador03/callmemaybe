import sys
import re
from src.trie import Trie
from src.menu import Menu
from src.io import import_json, write_output, InputFileError, escape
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


def walk(fn: list[dict], p: dict) -> str:
    walk = Walk(prompt_question(fn, p["prompt"]))
    prompt_ids = walk.get_ids('{"prompt": ' + escape(p["prompt"]) + ', ')
    maskPrompt = Trie(prompt_ids)
    maskName = Trie()
    for f in fn:
        ids = walk.get_ids('"name": "' + f["name"] + '", ')
        maskName.add(ids)
    walk.emit_tokens_trie(maskPrompt)
    fname = walk.emit_tokens_trie(maskName)
    fname = fname.split('"')[3]
    stateParams = Trie(walk.get_ids('"parameters": {'))
    walk.emit_tokens_trie(stateParams)
    stateParams.clear()
    params = list(get_parameters(fn, fname).items())
    for i, (pname, ptype) in enumerate(params):
        stateParams.add(walk.get_ids(f'"{pname}": '))
        walk.emit_tokens_trie(stateParams)
        stateParams.clear()
        match ptype:
            case "number":
                emit_number(params, p["prompt"], pname)
            case "string":
                emit_string(params, p["prompt"], pname)   
    return walk.get_result()


def main() -> None:
    try:
        fn = import_json("data/input/functions_definition.json")
        prompts = import_json("data/input/function_calling_tests.json")
        result: str = "[\n"
        for i, p in enumerate(prompts):
            result += walk(fn, p)
            if i < len(prompts) - 1:
                result += "},\n"
            else:
                result += "}\n"
        result += "]"
        write_output(result, "data/output/function_calls.json")
    except (InputFileError, RuntimeError) as e:
        print(f"error: {e}")
        sys.exit(1)
