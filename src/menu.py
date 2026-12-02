class Digits:

    def __init__(self) -> None:
        self._digits: list[int] = []
        self._singles: list[int] = []
        self._starters: list[int] = []
        self._stoppers: list[int] = []
        
    def set_digits(self, ids: int | list[int]) -> None:
        self._digits.append(ids)

    def set_single(self, ids: int | list[int]) -> None:
        self._singles.append(ids)
        for item in ids:
            if item not in self._digits:
                self.set_digits(ids)

    def set_starters(self, ids: int | list[int]) -> None:
        self._starters.append(ids)
        for item in ids:
            if item not in self._digits:
                self.set_digits(ids)

    def set_stoppers(self, ids: int | list[int]) -> None:
        self._stoppers.append(ids)
        for item in ids:
            if item not in self._digits:
                self.set_digits(ids)

    def allowed(self, emitted: list[int]) -> list[int] | None:
        legal = list(self._digits)
        if not emitted:
            legal += self._starters
        legal += [tid for tid in self._singles if tid not in emitted]
        if any(tid in self._digits for tid in emitted):
            legal += self._stoppers
        return legal
