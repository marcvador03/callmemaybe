from llm_sdk import Small_LLM_Model


class Trie:

    def __init__(self, llm: Small_LLM_Model) -> None:
        self._llm = llm
        self._seqs: list[list[int]] = []
        self.fn: list[dict] = []

    def add(self, fn_name: str) -> None:
        ids = self._llm.encode(fn_name).tolist()[0]
        self._seqs.append(ids)

    def children(self, emitted: list[int]) -> list[int] | None:
        x = len(emitted)
        mask: list[int] = [row[x] for row in self._seqs
                           if len(row) > x and row[:x] == emitted]
        if not mask:
            return None
        return mask
