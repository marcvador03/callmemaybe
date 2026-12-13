from typing import TypedDict


class FnDef(TypedDict):
    name: str
    description: str
    parameters: dict[str, dict[str, str]]
    returns: str


class TestEntry(TypedDict):
    prompt: str
