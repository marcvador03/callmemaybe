import sys
from llm_sdk import Small_LLM_Model
from src.state import State
from src.io import import_json, write_output, InputFileError


def emit_tokens(llm: Small_LLM_Model, state: State,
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


def get_parameters(fn: dict) -> list[dict]:
    params: dict = {}
    for name, d in fn["parameters"].items():
        params[name] = d["type"]
    print(params)


def walk(fn: list[dict], p: dict) -> str:
    llm = Small_LLM_Model()
    prompt = prompt_question(fn, p["prompt"])
    statePrompt = State()
    statePrompt.add(llm.encode('{"prompt": "' + p["prompt"] + '", ').tolist()[0])
    stateName = State()
    for f in fn:
        stateName.add(llm.encode('"name": "' + f["name"] + '", ').tolist()[0])
        get_parameters(f)
    stateParams = State()
    stateParams.add(llm.encode('"parameters": "xxx" }').tolist()[0])
    context: list[int] = llm.encode(prompt).tolist()[0]
    result: str = ""
    result += emit_tokens(llm, statePrompt, context)
    result += emit_tokens(llm, stateName, context)
    result += emit_tokens(llm, stateParams, context)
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
