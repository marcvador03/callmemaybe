from llm_sdk import Small_LLM_Model


class Rules:

    def __init__(self, llm: Small_LLM_Model) -> None:
        self._llm = llm
        self._seqs: list[list[int]] = []
        self.fn: list[dict] = []

    def add_name_rules(self, fn_name: str) -> None:
        ids = self._llm.encode(fn_name + '"' + ',' + '}').tolist()[0]
        self._seqs.append(ids)

    def get_id_logits(self, ids: list[int], x: int) -> int | None:
        logits = self._llm.get_logits_from_input_ids(ids)
        #print(f"Seqs. {self._seqs}")
        emitted: list[int] = ids[-x:] if x else []
        #print(f"Emitted: {emitted}")
        mask: list[int] = [row[x] for row in self._seqs
                           if len(row) > x and row[:x] == emitted]
        if not mask:
            return None
        allowed: list[tuple[int, float]]
        allowed = [(tid, score) for tid, score in enumerate(logits) 
                   if tid in mask]
        allowed.sort(key=lambda p: p[1], reverse=True)
        #print(f"x={x} history={emitted} menu={allowed[:4]}")
        #print(f"Allowed: {allowed[0][0]}")
        return allowed[0][0]
