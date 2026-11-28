import sys
from llm_sdk import Small_LLM_Model
from src.rules import Rules
from src.prompt import prompt_question
from src.json_io import import_json, output_json, InputFileError


def main() -> None:
    try:
        llm = Small_LLM_Model()
        rules = Rules(llm)
        rules.fn = import_json("data/input/functions_definition.json")
        for fn in rules.fn:
            rules.add_name_rules(fn["name"])
        prompts = import_json("data/input/function_calling_tests.json")
        output: list[dict] = []
        for p in prompts:
            prompt = prompt_question(rules.fn, p["prompt"])
            prompt_ids: list[int] = llm.encode(prompt).tolist()[0]
            x: int = 0
            answer_ids: list[int] = []
            while True:
                masked_id: int = rules.get_id_logits(prompt_ids, x)
                if masked_id is None:
                    break
                x = x + 1
                prompt_ids.append(masked_id)
                answer_ids.append(masked_id)
            output.append({"prompt": p["prompt"], "name": llm.decode(answer_ids)})
        print(output)
        output_json(output, "data/output/function_calls.json")
    except InputFileError as e:
        print(f"error: {e}")
        sys.exit(1)
