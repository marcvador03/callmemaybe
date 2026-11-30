class State:

    def __init__(self) -> None:
        self._mask: list[list[int]] = []
        
    def add(self, ids: str | list[str]) -> None:
        """Add a legal token id to the mask of that tie"""
        self._mask.append(ids)

    def allowed(self, emitted: list[int]) -> list[int] | None:
        """Return the legal next tokens following list of emitted based \
            on mask list, or None if mask list is exhausted """
        x = len(emitted)
        legal: list[int] = [row[x] for row in self._mask
                            if len(row) > x and row[:x] == emitted]
        if not legal:
            return None
        return legal
