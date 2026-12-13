from src.trie import Trie
from src.menu import Menu
from src.walk import Walk
from src.errors import AppError
from src.io import escape
from src.types import FnDef
import re


def get_parameters(fn: list[FnDef], fn_name: str) -> dict[str, str]:
    params: dict[str, str] = {}
    for f in fn:
        if f["name"] == fn_name:
            for p, d in f["parameters"].items():
                params[p] = d["type"]
            return params
    raise AppError(f"unknown function {fn_name!r}")


def emit_number(walk: Walk, pname: str, pos: int, is_last: bool) -> None:
    nt = Trie()
    stopper = '}' if is_last else ', '
    cands = [m.replace(' ', '')
             for m in re.findall(r'-?\d+(?:[ ]\d{3})*(?:\.\d+)?',
                                 walk.user_prompt)]
    if not cands:
        raise AppError(f"no number in prompt for param {pname!r}")
    j = pos if pos < len(cands) else len(cands) - 1
    nt.add(walk.get_ids(cands[j] + stopper))
    walk.emit_tokens_trie(nt)


def emit_string(walk: Walk, pname: str, is_last: bool) -> None:
    stopper = '"}' if is_last else '", '
    quoted = re.findall(r"'([^']*)'", walk.user_prompt)
    if quoted:
        st = Trie()
        for s in quoted:
            st.add(walk.get_ids('"' + escape(s)[1:-1] + stopper))
        walk.emit_tokens_trie(st)
    else:
        walk.add_to_output('"')
        pstr = Menu()
        pstr.set_items(walk.get_vids(walk.user_prompt))
        pstr.set_stoppers(walk.get_vids([stopper]))
        walk.emit_tokens_menu(pstr)
