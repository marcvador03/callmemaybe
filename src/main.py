from llm_sdk import Small_LLM_Model
from src.rules import Rules
from src.prompt import prompt_question
from src.inputs import import_json, InputFileError


def test() -> None:
    import_json("data/input/functions_definition.json")


def main() -> None:
    try:
        test()
    except InputFileError as e:
        print(f"error: {e}")
        exit(1)    
    exit(0)
    llm = Small_LLM_Model()
    fn = ['fn_name"', 'fn_weather"', 'fn_name_weather"', 'name"', 'fn_sum"']
    rules = Rules(llm)
    for name in fn:
        rules.add_name_rules(name)
    prompt = prompt_question(fn)
    ids: list[int] = llm.encode(prompt).tolist()[0]
    x: int = 0
    while True:
        masked_id: int = rules.get_id_logits(ids, x)
        if masked_id is None:
            break
        x = x + 1
        ids.append(masked_id)
    print(llm.decode(ids))