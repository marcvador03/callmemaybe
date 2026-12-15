from src.trie import Trie
from src.menu import Menu
from src.walk import Walk
from src.io import escape
import re


class ParameterEmitter:

    def __init__(self, walk: Walk) -> None:
        self.w = walk
        both = re.findall(r'"([^"]*)"|\'([^\']*)\'', walk.user_prompt)
        self.quotes: list[str] = [a if a is not None else b for a, b in both]
        self.nums: list[str] = re.findall(r'-?\d+(?:[ ]\d{3})*(?:\.\d+)?',
                                          walk.user_prompt)
        unquoted = re.sub(r'"[^"]*"|\'[^\']*\'', '', walk.user_prompt)
        self.full: list[int] = walk.get_vids(unquoted)
        self.pool: list[int] = list(self.full)

    def emit_parameter(self, i: int) -> None:
        pname, ptype = self.w.params[i]
        stateParams = Trie(self.w.get_ids(f'"{pname}": '))
        self.w.emit_tokens_trie(stateParams)
        stateParams.clear()
        is_last: bool = i == len(self.w.params) - 1
        match ptype:
            case "number":
                self.emit_number(is_last, i)
            case "string":
                if self.quotes:
                    emitted = self.emit_string_quotes(is_last)
                    used = next((s for s in self.quotes
                                 if escape(s) in emitted), "")
                    if used in self.quotes:
                        self.quotes.remove(used)
                        # print("removed")
                elif self.pool:
                    self.emit_string_unquote(is_last)

    def emit_number(self, is_last: bool, pos: int) -> None:
        nt = Trie()
        stopper = '}' if is_last else ', '
        # cands = [m.replace(' ', '')
        #        for m in re.findall(r'-?\d+(?:[ ]\d{3})*(?:\.\d+)?',
        #                           walk.user_prompt)]
        # if not cands:
        #    raise AppError(f"no number in prompt for param {pname!r}")
        j = pos if pos < len(self.nums) else len(self.nums) - 1
        nt.add(self.w.get_ids(self.nums[j] + stopper))
        self.w.emit_tokens_trie(nt)

    def emit_string_quotes(self, is_last: bool) -> str:
        stopper = '"}' if is_last else '", '
        # print("candidates: ")
        st = Trie()
        for s in self.quotes:
            # print(s)
            st.add(self.w.get_ids('"' + escape(s)[1:-1] + stopper))
        return self.w.emit_tokens_trie(st)

    def emit_string_unquote(self, is_last: bool) -> None:
        """Compose the value from unspent prompt tokens, then consume
        exactly what the model spent."""
        self.w.add_to_output('"')
        pstr = Menu()
        pstr.set_single(list(self.pool) or self.full)
        pstr.set_stoppers(self.w.get_vids(['"']))
        spent: list[int] = self.w.emit_tokens_menu(pstr)
        for tid in spent:
            if tid in self.pool:
                self.pool.remove(tid)
        self.w.add_to_output('}' if is_last else ', ')
