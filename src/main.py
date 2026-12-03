import sys, re
from llm_sdk import Small_LLM_Model
from src.trie import Trie
from src.menu import Menu
from src.io import import_json, write_output, InputFileError, escape
from src.walk import Walk


# def emit_tokens_trie(llm: Small_LLM_Model, state: Trie,
#                      context: list[int]) -> list[int]:
#     emitted: list[int] = []
#     while True:
#         logits = llm.get_logits_from_input_ids(context)
#         mask = state.allowed(emitted)
#         if mask is None:
#             break
#         allowed = [(tid, score) for tid, score in enumerate(logits)
#                    if tid in mask]
#         allowed.sort(key=lambda p: p[1], reverse=True)
#         emitted.append(allowed[0][0])
#         context.append(allowed[0][0])

#     return llm.decode(emitted)


# def emit_tokens_number(llm: Small_LLM_Model, digits: Digits,
#                        context: list[int]) -> list[int]:
#     emitted: list[int] = []
#     while True:
#         print(f"Context: {llm.decode(context)}:")
#         logits = llm.get_logits_from_input_ids(context)
#         mask = digits.allowed(emitted)
#         if mask is None:
#             break
#         allowed = [(tid, score) for tid, score in enumerate(logits)
#                    if tid in mask]
#         allowed.sort(key=lambda p: p[1], reverse=True)        
#         print(f"Picked: {llm.decode(allowed[0][0])}")
#         emitted.append(allowed[0][0])
#         context.append(allowed[0][0])
#         if allowed[0][0] in digits.get_stoppers():
#             break
#     return llm.decode(emitted)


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
                nt = Trie()
                stopper = '}' if i == len(params) - 1 else ', '
                cands = [m.replace(' ', '')
                         for m in re.findall(r'-?\d+(?:[ ]\d{3})*(?:\.\d+)?', p["prompt"])]
                if not cands:
                    raise RuntimeError(f"no number in prompt for param {pname!r}")
                j = i if i < len(cands) else len(cands) - 1
                nt.add(walk.get_ids(cands[j] + stopper))
                walk.emit_tokens_trie(nt)  
            case "string":
                quoted = re.findall(r"'([^']*)'", p["prompt"])
                if quoted:
                    st = Trie()
                    stopper = '"}' if i == len(params) - 1 else '", '
                    for s in quoted:
                        st.add(walk.get_ids('"' + s + stopper))
                    walk.emit_tokens_trie(st)
                else:
                    walk.add_to_output('"')
                    pstr = Menu()
                    pstr.set_items(walk.get_vids(p["prompt"]))
                    if i == len(params) - 1:
                        pstr.set_stoppers(walk.get_vids(['"}']))
                    else:
                        pstr.set_stoppers(walk.get_vids(['", ']))
                    walk.emit_tokens_menu(pstr)
    #walk.add_to_output('}')
    return walk.get_result()


def prompt_question(fn: list[dict], user_question: str) -> str:
    menu: list[str] = [f'{f["name"]}: {f["description"]}' for f in fn]
    context = f'Available functions: \n{', \n'.join(menu)}\n\n'
    question = "Question: " + user_question
    helper =  '\n\nCreate a json containing the prompt, the function name '\
              'and the parameters, where the parameters contain values extracted from the question.\n'
    prompt = context + question + helper
    return prompt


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
        print(result)
        write_output(result, "data/output/function_calls.json")
    except (InputFileError, RuntimeError) as e:
        print(f"error: {e}")
        sys.exit(1)
