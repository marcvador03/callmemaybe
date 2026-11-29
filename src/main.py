import sys
from llm_sdk import Small_LLM_Model
from src.consdec import ConstrainedDecoding
from src.prompt import prompt_question
from src.json_io import import_json, write_output, InputFileError


def main() -> None:
    try:
        llm = Small_LLM_Model()
        cd = ConstrainedDecoding(llm)
        cd.fn = import_json("data/input/functions_definition.json")
        for fn in cd.fn:
            cd.add_rule(fn["name"])
        prompts = import_json("data/input/function_calling_tests.json")
        output: str = ""
        for p in prompts:
            prompt = prompt_question(cd.fn, p["prompt"])
            prompt_ids: list[int] = llm.encode(prompt).tolist()[0]
            x: int = 0
            answer_ids: list[int] = []
            while True:
                masked_id: int = cd.get_id_logits(prompt_ids, x)
                if masked_id is None:
                    break
                x = x + 1
                prompt_ids.append(masked_id)
                answer_ids.append(masked_id)
            output = output + '"prompt: "' + p["prompt"] + '\n"name: "' + llm.decode(answer_ids) + '\n '
        print(output)
        write_output(output, "data/output/function_calls.json")
    except InputFileError as e:
        print(f"error: {e}")
        sys.exit(1)
