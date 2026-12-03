from llm_sdk import Small_LLM_Model
from src.trie import Trie
from src.digits import Digits


class Walk:

    def __init__(self, prompt: str) -> None:
        self.llm = Small_LLM_Model()
        self.context: list[int] = self.get_ids(prompt)
        #self.prompt_len = len(self.context)
        self.result: list[int] = []

    def add_to_context(self, text: str) -> list[int]:
        ids = self.get_ids(text)
        self.context += ids
        return ids

    def get_ids(self,  text: str) -> list[int]:
        return self.llm.encode(text).tolist()[0]

    def get_result(self) -> str:
        return self.llm.decode(self.result)

    def emit_tokens_trie(self, state: Trie) -> list[int]:
        emitted: list[int] = []
        while True:
            logits = self.llm.get_logits_from_input_ids(self.context)
            mask = state.allowed(emitted)
            if mask is None:
                break
            allowed = [(tid, score) for tid, score in enumerate(logits)
                       if tid in mask]
            allowed.sort(key=lambda p: p[1], reverse=True)
            emitted.append(allowed[0][0])
            self.context.append(allowed[0][0])
        self.result.extend(emitted)
        return self.llm.decode(emitted)

    def emit_tokens_number(self, digits: Digits) -> list[int]:
        emitted: list[int] = []
        while True:
            #print(f"Context: {self.llm.decode(self.context)}:")
            logits = self.llm.get_logits_from_input_ids(self.context)
            mask = digits.allowed(emitted)
            if mask is None:
                break
            allowed = [(tid, score) for tid, score in enumerate(logits)
                       if tid in mask]
            allowed.sort(key=lambda p: p[1], reverse=True)        
            #print(f"Picked: {self.llm.decode(allowed[0][0])}")
            emitted.append(allowed[0][0])
            self.context.append(allowed[0][0])
            if allowed[0][0] in digits.get_stoppers():
                break
        self.result.extend(emitted)
        return self.llm.decode(emitted)

    def audit(self) -> None:
        print(f"Context: {self.llm.decode(self.context)}")
        print(f"Result: {self.llm.decode(self.result)}")
