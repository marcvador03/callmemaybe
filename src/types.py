from pydantic import BaseModel


class FnDef(BaseModel):
    name: str
    description: str
    parameters: dict[str, dict[str, str]]
    returns: dict[str, str]


class TestEntry(BaseModel):
    prompt: str
