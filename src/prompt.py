def prompt_question(fn: list[dict], q: str) -> str:
    menu: list[str] = [f'{f["name"]}: {f["description"]}' for f in fn]
    context = f'Available functions: \n{', \n'.join(menu)}\n\n'
    #question = "Question: " + input("Your question:")
    question = "Question: " + q
    prompt = context + question + '\n\nAnswer: {"name": "'
    return prompt

