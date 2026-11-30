import sys
from llm_sdk import Small_LLM_Model
from src.state import State
from src.prompt import prompt_question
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


def walk(fn_names: list[dict], p: dict) -> str:
    llm = Small_LLM_Model()
    prompt = prompt_question(fn_names, p["prompt"])
    statePrompt = State()
    statePrompt.add(llm.encode('{"prompt": "' + p["prompt"] + '", ').tolist()[0])
    stateName = State()
    for fn in fn_names:
        stateName.add(llm.encode('"name": "' + fn["name"] + '", ').tolist()[0])
    stateParams = State()
    stateParams.add(llm.encode('"parameters": "xxx" }').tolist()[0])
    context: list[int] = llm.encode(prompt).tolist()[0]
    result: str = ""
    result += emit_tokens(llm, statePrompt, context)
    result += emit_tokens(llm, stateName, context)
    result += emit_tokens(llm, stateParams, context)
    return result


def main() -> None:
    try:
        fn_names = import_json("data/input/functions_definition.json")
        prompts = import_json("data/input/function_calling_tests.json")
        result: str = "[\n"
        for p in prompts:
            result += walk(fn_names, p) + '\n'
        result += "\n]"
        print(result)
        write_output(result, "data/output/function_calls.json")
    except InputFileError as e:
        print(f"error: {e}")
        sys.exit(1)
