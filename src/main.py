import sys
from llm_sdk import Small_LLM_Model
from src.trie import Trie
from src.io import import_json, write_output, InputFileError


def emit_tokens_row(llm: Small_LLM_Model, state: Trie,
                context: list[int]) -> list[int]:
    emitted: list[int] = []
    while True:
        logits = llm.get_logits_from_input_ids(context)
        mask = state.allowed(emitted)
        if mask is None:
            break
        allowed = [(tid, score) for tid, score in enumerate(logits)
                   if tid in mask]
        allowed.sort(key=lambda p: p[1], reverse=True)
        emitted.append(allowed[0][0])
        context.append(allowed[0][0])

    return llm.decode(emitted)


def emit_tokens_menu(llm: Small_LLM_Model, state: Trie,
                context: list[int]) -> list[int]:
    emitted: list[int] = []
    while True:
        logits = llm.get_logits_from_input_ids(context)
        mask = state.allowed(emitted)
        if mask is None:
            break
        allowed = [(tid, score) for tid, score in enumerate(logits)
                   if tid in mask]
        allowed.sort(key=lambda p: p[1], reverse=True)
        emitted.append(allowed[0][0])
        context.append(allowed[0][0])

    return llm.decode(emitted)


def get_parameters(fn: list[dict], fn_name: str) -> dict | None:
    params: dict = {}
    for f in fn:
        if f["name"] == fn_name:
            for p, d in f["parameters"].items():
                params[p] = d["type"]
            return params
    return None


def set_parameters_rule(parameters: dict) -> None:
    for p in parameters:
        print(p)


def walk(fn: list[dict], p: dict) -> str:
    llm = Small_LLM_Model()
    prompt = prompt_question(fn, p["prompt"])
    statePrompt = Trie()
    statePrompt.add(llm.encode('{"prompt": "' + p["prompt"] + '", ').tolist()[0])
    stateName = Trie()
    for f in fn:
        stateName.add(llm.encode('"name": "' + f["name"] + '", ').tolist()[0])

    stateParams = Trie()
    context: list[int] = llm.encode(prompt).tolist()[0]
    result: str = ""
    result += emit_tokens_row(llm, statePrompt, context)
    tmp = emit_tokens_row(llm, stateName, context)
    result += tmp
    name = tmp.removeprefix('"name": "').removesuffix('", ')
    stateParams.add(llm.encode('"parameters": {').tolist()[0])
    params = get_parameters(fn, name)
    for name, type in params.items():
        stateParams.add(llm.encode(f'"{name}": ').tolist()[0])
        match type:
            case "number":
                DIGITS = "0123456789.-"
                stateParams.add(llm.encode(DIGITS).tolist()[0])
    stateParams.add(llm.encode('"parameters": "xxx" }').tolist()[0])
    result += emit_tokens_menu(llm, stateParams, context)
    return result


def prompt_question(fn: list[dict], user_question: str) -> str:
    menu: list[str] = [f'{f["name"]}: {f["description"]}' for f in fn]
    context = f'Available functions: \n{', \n'.join(menu)}\n\n'
    question = "Question: " + user_question
    prompt = context + question + '\n\nIdentify function name and create a json with prompt, name and parameters: "'
    return prompt


def main() -> None:
    try:
        fn = import_json("data/input/functions_definition.json")
        prompts = import_json("data/input/function_calling_tests.json")
        result: str = "[\n"
        for p in prompts:
            result += walk(fn, p) + '\n'
        result += "\n]"
        print(result)
        write_output(result, "data/output/function_calls.json")
    except InputFileError as e:
        print(f"error: {e}")
        sys.exit(1)
