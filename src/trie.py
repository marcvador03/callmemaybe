from src.errors import AppError


class Trie:

    def __init__(self, ids: list[int] | None = None) -> None:
        """Create an empty set of candidate rows, optionally
        seeded with one row."""
        self._trie: list[list[int]] = []
        if ids is not None:
            self.add(ids)

    def add(self, ids: list[int]) -> None:
        """Append ids as one candidate row; an empty row is
        rejected as AppError."""
        if not ids:
            raise AppError("cannot add an empty list")
        self._trie.append(ids)

    def clear(self) -> None:
        """Remove all candidate rows."""
        self._trie.clear()

    def allowed(self, emitted: list[int]) -> list[int] | None:
        """Return the next-token ids of every row matching the emitted prefix,
        or None when no row matches (the walk is done)."""
        x = len(emitted)
        legal: list[int] = [row[x] for row in self._trie
                            if len(row) > x and row[:x] == emitted]
        if not legal:
            return None
        return legal
