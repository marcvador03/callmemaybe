from llm_sdk import Small_LLM_Model
from src.rules import Rules
from src.prompt import prompt_question
from src.inputs import import_json, InputFileError


def main() -> None:
    try:
        llm = Small_LLM_Model()
        rules = Rules(llm)
        rules.fn = import_json("data/input/functions_definition.json")
        for fn in rules.fn:
            rules.add_name_rules(fn["name"])
        prompt = prompt_question(rules.fn)
        ids: list[int] = llm.encode(prompt).tolist()[0]
        x: int = 0
        while True:
            masked_id: int = rules.get_id_logits(ids, x)
            if masked_id is None:
                break
            x = x + 1
            ids.append(masked_id)
        print(llm.decode(ids))
    except InputFileError as e:
        print(f"error: {e}")
        exit(1)

    #fn = ['fn_name"', 'fn_weather"', 'fn_name_weather"', 'name"', 'fn_sum"']
