from llm_sdk import Small_LLM_Model
from src.trie import Trie
from src.menu import Menu
from src.errors import AppError
from src.io import get_vocab_from_json


class Walk:

    def __init__(self, context: str, user_prompt: str, fn: list[dict],
                 llm: Small_LLM_Model) -> None:
        self.llm = llm
        path: str = self.llm.get_path_to_vocab_file()
        self.vocab, self.id_to_text = self.get_vocab(path)
        self.context: list[int] = self.get_ids(context)
        self.result: list[int] = []
        self.user_prompt: str = user_prompt
        self.fn: list[dict] = fn
        self.params: list[tuple] = []

    def add_to_output(self, text: str) -> list[int]:
        ids = self.get_ids(text)
        self.result += ids
        return ids

    def get_ids(self,  text: str | list[str]) -> list[int]:
        if isinstance(text, list):
            out: list[int] = []
            for s in text:
                out += self.llm.encode(s).tolist()[0]
            return out
        ids: list[int] = self.llm.encode(text).tolist()[0]
        return ids

    def get_vids(self,  text: str | list[str]) -> list[int]:
        out: list[int] = self.get_ids(text)
        for tid in out:
            text = self.id_to_text[tid]
            if text.startswith('Ġ'):
                bare = self.vocab.get(text[1:])
                if bare is not None:
                    out.append(bare)
        return out

    def get_result(self) -> str:
        return str(self.llm.decode(self.result))

    def emit_tokens_trie(self, state: Trie) -> str:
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
        return str(self.llm.decode(emitted))

    def emit_tokens_num(self, state: Trie) -> str:
        emitted: list[int] = []
        while True:
            logits = self.llm.get_logits_from_input_ids(self.context)
            mask = state.allowed(emitted)
            if mask is None:
                break
            allowed = [(tid, score) for tid, score in enumerate(logits)
                       if tid in mask]
            allowed.sort(key=lambda p: p[1], reverse=True)
            self.context.append(allowed[0][0])
        self.result.extend(emitted)
        return str(self.llm.decode(emitted))

    def emit_tokens_menu(self, digits: Menu) -> str:
        emitted: list[int] = []
        for _ in range(200):
            logits = self.llm.get_logits_from_input_ids(self.context)
            mask = digits.allowed(emitted)
            if mask is None:
                break
            if not emitted:
                mask = [t for t in mask
                        if not self.id_to_text.get(t, '').startswith('Ġ')]
            allowed = [(tid, score) for tid, score in enumerate(logits)
                       if tid in mask]
            allowed.sort(key=lambda p: p[1], reverse=True)
            emitted.append(allowed[0][0])
            self.context.append(allowed[0][0])
            if allowed[0][0] in digits.stoppers:
                break
        else:
            raise AppError(
                f"menu walk never reached a stopper\n"
                f"  emitted head: {self.llm.decode(emitted[:20])!r}\n"
                f"  emitted tail: {self.llm.decode(emitted[-15:])!r}\n"
                f"  context tail: {self.llm.decode(self.context[-40:])!r}")
        self.result.extend(emitted)
        return str(self.llm.decode(emitted))

    def get_vocab(self, path: str) -> tuple[dict[str, int], dict[int, str]]:
        return get_vocab_from_json(path)

    def audit(self) -> None:
        print(f"Context: {self.llm.decode(self.context)}")
        print(f"Result: {self.llm.decode(self.result)}")

    def print_id(self, ids: list[int]) -> str:
        s: str = self.llm.decode(ids)
        print(s)
        return s
