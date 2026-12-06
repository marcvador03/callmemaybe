from src.errors import AppError


class Menu:

    def __init__(self) -> None:
        self._items: list[int] = []
        self._singles: list[int] = []
        self._starters: list[int] = []
        self.stoppers: list[int] = []

    def set_items(self, ids: int | list[int]) -> None:
        if isinstance(ids, int):
            ids = [ids]
        self._items += ids

    def set_single(self, ids: int | list[int]) -> None:
        if isinstance(ids, int):
            ids = [ids]
        self._singles += ids

    def set_starters(self, ids: int | list[int]) -> None:
        if isinstance(ids, int):
            ids = [ids]
        self._starters += ids

    def set_stoppers(self, ids: int | list[int]) -> None:
        if isinstance(ids, int):
            ids = [ids]
        self.stoppers += ids

    def allowed(self, emitted: list[int]) -> list[int] | None:
        legal = list(self._items)
        if not emitted:
            legal += self._starters
        legal += [tid for tid in self._singles if tid not in emitted]
        if any(tid in self._items for tid in emitted):
            legal += self.stoppers
        if not legal:
            raise AppError("menu has no legal tokens")
        return legal
