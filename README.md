*This project has been created as part of the 42 curriculum by mfleury.*  
*This is NOT a vibe-coded project: I used LLMs to understand concepts or as glorified search, and to generate the initial draft of this README, later revised by me.*

# Call Me Maybe: Function Calling with Constrained Decoding

## Description

Ever wondered how an AI doing generative chat can also take actions such as cancelling an order, booking a meeting, ...? To act, a model must output machine-readable instructions called **function calls**, for example:

```json
{"name": "fn_add_numbers", "parameters": {"a": 2, "b": 3}}
```

Problem is that language models generate free text. Asked for JSON, they often produce broken syntax, invent parameters, or drift mid-output without knowing when to stop. Production AI systems solve this with **constrained decoding**: at every generation step, the program removes (masks) the vocabulary tokens that would break the required format, so the model physically cannot produce an invalid function call.

This project implements that mechanism from scratch, in pure Python, on top of a small local model (Qwen3-0.6B) with direct access to its logits and vocabulary. Given a natural-language prompt, the program guarantees a schema-valid function call as output. The model is only ever allowed to vote on choices that cannot break the format.

In industry terms, this is the same technique behind "function calling" and "tool use" in commercial LLM APIs and behind grammar-based decoding in inference engines (llama.cpp grammars, guided generation). No ML frameworks were used: the decoding loop, token masks, and format state machine are hand-built.

## Known limitations and next steps

The core project and its machine are working, but still missing some elements required for a nice polished version:

- *Exception Management*: some exceptions were implemented, but they need a thorough review of cases to ensure the program exits nicely
- *Machine output refinement*: review cases where the LLM produces incorrect output (wrong function or wrong parameter)
- *Clean readable code*: especially in the main, a big portion of the code can be sliced properly into functions and other files. I like short functions.
- *More test cases...*

and the subject proposes some bonuses which I plan to look at, especially integrating other LLM models beyond Qwen, visualization of the generation process, ...

## Instructions

Requirements: Python 3.10+, `uv`, `numpy`, `pydantic`. Using ML frameworks directly (pytorch, transformers, dspy, outlines) is forbidden by the subject (*but obviously a simple lightweight Hugging Face causal-LM wrapper was provided*).

```bash
# run with default paths
uv run python -m src

# run with explicit paths
uv run python -m src \
  --functions_definition data/functions_definition.json \
  --input data/input.json \
  --output output/function_calls.json

# lint
flake8 src/
mypy src/
```

The output is a JSON array, one object per prompt, each with `prompt`, `name`, and `parameters`.

## Algorithm Explanation

The program reads the model's vocabulary and, at each step, asks the model for logits over the full token set. It then builds a **ballot**: the set of tokens that are legal in the current state. Illegal tokens get their logits masked to minus infinity before sampling. The format is therefore enforced token by token, not checked after the fact.

Each function call object is produced by a sequence of **walks**, one per output segment:

```mermaid
flowchart TD
  P["Input prompt"] --> E["Echo walk: prompt text, JSON-escaped"]
  E --> N["Name walk: trie of function names"]
  N --> S["Skeleton rows: param keys, colons, braces"]
  S --> C{"Parameter type"}
  C -->|number| NT["Number trie: candidates extracted from the prompt, in order"]
  C -->|string| ST["String trie: quoted phrases extracted from the prompt"]
  NT --> X["Stopper rows: closing quotes, braces, commas"]
  ST --> X
  X --> O["Object appended to results array"]
  O --> W["Raw write to output file"]
```

The walk types, in order of strictness:

1. **Skeleton rows (forced).** Structural tokens like `"parameters": {` are emitted by a walk with a single legal token at each step. The model has no vote on structure. This is why the output can never be malformed JSON.
2. **Trie walks (selection).** A trie (prefix tree) holds the only legal continuations. For function names, the trie contains the declared function names. For number parameters, the trie holds numeric candidates extracted from the prompt by regex, mapped positionally: first number to the first parameter, second to the second. For string parameters, the trie holds phrases that appear quoted in the prompt. Every candidate row ends with its own closing token (quote, brace, comma), so selecting a candidate also terminates it.
3. **Menu walks (composition).** Where the value is not stated in the prompt, the model composes freely from prompt tokens, with stopper tokens available at every step. A hard step cap bounds every walk, so no walk can loop forever.

Numbers are normalized before tokenization: thousands separators (`1 000 000` becomes `1000000`) and decimal forms are extracted as clean candidates. The prompt echo is JSON-escaped before tokenization (`json.dumps` on the prompt text alone), so quotes inside a prompt can never break the enclosing string.

The output file is written raw: the machine's text is already valid JSON, and no serializer touches it.

## Design Decisions

- **Extract, then select.** Values stated in the prompt are harvested by regex and offered as candidates, instead of asking the model to compose them digit by digit. This eliminated a class of failures (repeated digits, missing minus signs) and turned generation into selection, a task small models are reliably good at.
- **Delegate by measured competence.** The model votes where measurements showed it is strong (choosing a stated value, choosing a function name). The machine forces everything the model is weak at (counting, balancing braces, closing strings).
- **Stoppers ride the rows.** Every candidate row contains its own terminator. Termination is by construction, not by hope.
- **One serializer, one place.** The only JSON serializer call in the pipeline escapes the prompt text before tokenization. Everything else is machine-written and machine-guaranteed.

## Performance Analysis

Measured on the 11 subject prompts, end to end:

- **Validity: 11/11.** Every output file parses as a JSON array of 11 objects. This is guaranteed by construction (forced skeleton, trie rows, escaping at the source) and verified by `json.loads` after each run.
- **Reliability: 100% termination.** Every walk has a hard step cap. No run can hang.
- **Accuracy: 8/11 exact matches** (correct function and correct parameter values). The three misses are valid calls with wrong content, in two documented classes:
  - one function misroute: the model picks a number function for the phrasing "Replace all numbers..." (semantic, not structural);
  - two parameter-selection misses: the right function is called, but a regex/replacement parameter receives the wrong candidate (the needed value, such as `[aeiou]`, is not stated in the prompt).
- **Speed.** Work per prompt is bounded: one forward pass per emitted token, fixed maximum tokens per walk, no retries. The whole suite runs in a single pass.

## Challenges Faced

- **Digit loops.** Free composition ('Menu' model) let the model repeat digit tokens indefinitely. Solution: tries with a stopper, so termination became guaranteed.
- **Token variants.** Menus need both spellings of a word (with and without leading space); trie rows need exact token sequences. One tokenizer function serving both corrupted multi-word rows. Solution: separate exact tokenizer (tries) from variant tokenizer (menus).

## Testing Strategy

- **Suite runs.** The 11 subject prompts, run end to end, compared against the expected answers field by field.
- **Validity gate.** `json.loads` on the output file after every run, plus structural checks (array of objects, all keys present). A broken file can never pass silently.
- **Single-prompt runs.** Every bug was reproduced in isolation with one prompt before being fixed.
- **Adversarial cases.** Negative decimals, thousands separators, prompts containing double quotes, multi-word quoted strings, and prompts mixing several quoted values.
- *To be added: unit testing and full exception tests*

## Example Usage

Input (`data/input.json`, excerpt):

```json
[
  {"prompt": "What is the sum of 2 and 3?"},
  {"prompt": "Reverse the string 'hello'"},
  {"prompt": "Replace all numbers in \"Hello 34 I'm 233 years old\" with NUMBERS"}
]
```

Run:

```bash
uv run python -m src --input data/input.json --output output/function_calls.json
```

Output (`output/function_calls.json`, excerpt):

```json
[
  {"prompt": "What is the sum of 2 and 3?", "name": "fn_add_numbers", "parameters": {"a": 2, "b": 3}},
  {"prompt": "Reverse the string 'hello'", "name": "fn_reverse_string", "parameters": {"s": "hello"}},
  {"prompt": "Replace all numbers in \"Hello 34 I'm 233 years old\" with NUMBERS", "name": "fn_get_square_root", "parameters": {"a": 34}}
]
```

The third example shows the guarantee at work: the prompt contains double quotes, they are escaped inside the echo, and the file still parses.

## Resources

- 42 school subject PDF: Call Me Maybe (AI branch)
- [JSON specification, ECMA-404](https://ecma-international.org/publications-and-standards/standards/ecma-404/)
- [Brandon T. Willard and Rémi Louf, "Efficient Guided Generation for Large Language Models" (arXiv:2307.09702)](https://arxiv.org/abs/2307.09702): the original paper on FSM-based logit masking; its authors went on to create Outlines
- [Outlines documentation](https://outlines-dev.github.io/outlines/): grammar-constrained sampling in a production library
- [llama.cpp GBNF grammars](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md): constrained decoding in a production inference engine

### How AI was used

AI assistants were used as a learning and debugging partner throughout: explaining tokenizer and logit concepts, diagnosing failure patterns from output samples, and stress-testing design decisions. All code was written by the author; the assistant never produced project code. Per-run outputs shown in this README come from the actual program.

*This project has been created as part of the 42 curriculum by mfleury.*  
*This is NOT a vibe-coded project: I used LLMs to understand concepts or as glorified search, and to generate the initial draft of this README, later revised by me.*