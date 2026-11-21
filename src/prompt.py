def prompt_question(fn_names: str | list[str]) -> str:

    context = f'Available functions: \n{fn_names} \
        Add two numbers together and return their sum.\n\n'
    #question = "Question: " + input("Your question:")
    question = "Question: 2 + 2?"
    prompt = context + question + '\n\nAnswer: {"name": "'
    return prompt
