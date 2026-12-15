import numpy as np
from typing import cast
from llm_sdk import Small_LLM_Model
from src.trie import Trie
from src.menu import Menu
from src.io import get_vocab_from_json
from src.types import FnDef


class Walk:

    def __init__(self, context: str, user_prompt: str, fn: list[FnDef],
                 llm: Small_LLM_Model) -> None:
        """Initialize the walk state: model, vocabulary, tokenized context,
        empty result, and the function definitions."""
        self.llm = llm
        path: str = self.llm.get_path_to_vocab_file()
        self.vocab, self.id_to_text = self.get_vocab(path)
        self.context: list[int] = self.get_ids(context)
        self.result: list[int] = []
        self.user_prompt: str = user_prompt
        self.fn: list[FnDef] = fn
        self.params: list[tuple[str, str]] = []

    def add_to_output(self, text: str) -> list[int]:
        """Append the token ids of text directly to the result,
        without consulting the model."""
        ids = self.get_ids(text)
        self.result += ids
        return ids

    def get_ids(self,  text: str | list[str]) -> list[int]:
        """Encode a string or a list of strings
        into a flat list of token ids."""
        if isinstance(text, list):
            out: list[int] = []
            for s in text:
                out += self.llm.encode(s).tolist()[0]
            return out
        ids: list[int] = self.llm.encode(text).tolist()[0]
        return ids

    def get_vids(self,  text: str | list[str]) -> list[int]:
        """Return the token ids of text plus,
        for every space-prefixed (Ġ) token, the id of its bare variant."""
        out: list[int] = self.get_ids(text)
        for tid in out:
            text = self.id_to_text[tid]
            if text.startswith('Ġ'):
                bare = self.vocab.get(text[1:])
                if bare is not None:
                    out.append(bare)
        return out

    def get_result(self) -> str:
        """Decode the accumulated result ids back into text."""
        return str(self.llm.decode(self.result))

    def emit_tokens_trie(self, state: Trie) -> str:
        """Emit tokens greedily, restricted at each step to the
        trie's legal continuations, until no candidate matches;
        extends both context and result."""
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
            # print(f"emitted: {self.llm.decode(allowed[0][0])}")
            self.context.append(allowed[0][0])
        self.result.extend(emitted)
        return str(self.llm.decode(emitted))

    def emit_tokens_num(self, state: Trie) -> str:
        """Emit tokens restricted by the given trie
        until no candidate matches."""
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

    def logprobs(self, context: list[int]) -> np.ndarray:
        """log-softmax over the logits for this context."""
        x: np.ndarray = np.asarray(
            self.llm.get_logits_from_input_ids(context))
        shifted: np.ndarray = x - x.max()
        z: float = float(np.exp(shifted).sum())
        return cast(np.ndarray, shifted - np.log(z))

    def emit_tokens_menu(self, digits: Menu, beam: int = 1) -> list[int]:
        """Emit tokens from the menu's ballot
        (items, starters, singles, stoppers) until a stopper is chosen,
        with a 200-step cap that raises AppError."""
        Hyp = tuple[list[int], list[int], float]
        tests: list[Hyp] = [([], list(self.context), 0.0)]
        finished: list[Hyp] = []
        for _ in range(500):
            if not tests:
                break
            next_test: list[Hyp] = []
            for emitted, context, score in tests:
                logits = self.logprobs(context)
                mask = digits.allowed(emitted)
                # print(f"Mask: {mask}")
                if mask is None:
                    finished.append((emitted, context, score))
                    continue
                if not emitted:
                    mask = [t for t in mask
                            if not self.id_to_text.get(t, '').startswith('Ġ')]
                ranked = sorted(mask, key=lambda t: (-logits[t], t))[:beam]
                for t in ranked:
                    s = logits[t]
                    new = (emitted + [t], context + [t], score + s)
                    if t in digits.stoppers:
                        finished.append(new)
                    else:
                        next_test.append(new)
            next_test.sort(key=lambda w: w[2], reverse=True)
            tests = next_test[:beam]
        else:
            emitted, context, score = tests[0]
            logits = self.logprobs(context)
            stop = max(digits.stoppers, key=lambda t: logits[t])
            finished.append((emitted + [stop], context + [stop],
                             score + logits[stop]))
        best = max(finished, key=lambda w: w[2])
        emitted = best[0]
        self.context.extend(emitted)
        self.result.extend(emitted)
        return emitted

    def get_vocab(self, path: str) -> tuple[dict[str, int], dict[int, str]]:
        """Load the vocabulary file and return both mapping directions."""
        return get_vocab_from_json(path)

    def audit(self,
              trie: Trie | None = None,
              menu: Menu | None = None) -> None:
        """Print the decoded context and result for debugging."""
        print(f"Context: {self.llm.decode(self.context)}\n")
        print(f"Result: {self.llm.decode(self.result)}\n")

    def print_id(self, ids: list[int]) -> str:
        """Decode, print, and return the text for a list of token ids"""
        s: str = self.llm.decode(ids)
        print(s)
        return s
