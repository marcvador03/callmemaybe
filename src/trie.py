class Trie:

    def __init__(self) -> None:
        self._mask: list[list[int]] = []
        
    def add(self, tokens: str | list[str]) -> None:
        """Add a legql token id to the mask of that tie"""
        if isinstance(list[str]):
            for token in tokens:
                id = self._llm.encode(token).tolist()[0]
                self._mask.append(id)
        else:
            id = self._llm.encode(tokens).tolist()[0]
            self._mask.append(id)

    def children(self, emitted: list[int]) -> list[int] | None:
        """Return the legal next tokens following list of emitted based \
            on mask list, or None if mask list is exhausted """
        x = len(emitted)
        legal: list[int] = [row[x] for row in self._mask
                            if len(row) > x and row[:x] == emitted]
        if not legal:
            return None
        return legal
