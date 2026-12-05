def get_parameters(fn: list[dict], fn_name: str) -> dict | None:
    params: dict = {}
    for f in fn:
        if f["name"] == fn_name:
            for p, d in f["parameters"].items():
                params[p] = d["type"]
            return params
    return None


#def set_parameters_rule(parameters: dict) -> None:
#    for p in parameters:
#        print(p)


def emit_number(params: list[dict], prompt: str, pname) -> None:
    nt = Trie()
    stopper = '}' if i == len(params) - 1 else ', '
    cands = [m.replace(' ', '')
                for m in re.findall(r'-?\d+(?:[ ]\d{3})*(?:\.\d+)?', prompt)]
    if not cands:
        raise RuntimeError(f"no number in prompt for param {pname!r}")
    j = i if i < len(cands) else len(cands) - 1
    nt.add(walk.get_ids(cands[j] + stopper))
    walk.emit_tokens_trie(nt)  

def emit_string(params: list[dict], prompt: str, pname) -> None:
    quoted = re.findall(r"'([^']*)'", prompt)
    if quoted:
        st = Trie()
        stopper = '"}' if i == len(params) - 1 else '", '
        for s in quoted:
            st.add(walk.get_ids('"' + s + stopper))
        walk.emit_tokens_trie(st)
    else:
        walk.add_to_output('"')
        pstr = Menu()
        pstr.set_items(walk.get_vids(prompt))
        if i == len(params) - 1:
            pstr.set_stoppers(walk.get_vids(['"}']))
        else:
            pstr.set_stoppers(walk.get_vids(['", ']))
        walk.emit_tokens_menu(pstr)
