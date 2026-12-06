from src.errors import AppError


class Trie:

    def __init__(self, ids: list[int] | None = None) -> None:
        self._trie: list[list[int]] = []
        if ids is not None:
            self.add(ids)

    def add(self, ids: list[int]) -> None:
        if not ids:
            raise AppError("cannot add an empty list")
        self._trie.append(ids)

    def clear(self) -> None:
        self._trie.clear()

    def allowed(self, emitted: list[int]) -> list[int] | None:
        x = len(emitted)
        legal: list[int] = [row[x] for row in self._trie
                            if len(row) > x and row[:x] == emitted]
        if not legal:
            return None
        return legal
