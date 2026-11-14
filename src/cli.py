from llm_sdk import Small_LLM_Model


def main() -> None:
    print("hello")
    llm = Small_LLM_Model()
    ids = llm.encode("hello world")
    print(f"IDs: {ids}")
