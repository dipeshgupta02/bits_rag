"""Time each model in our fallback chain on the same real question."""
import time

from llm import DEFAULT_MODEL, FALLBACK_MODELS, client
from rag import SYSTEM_PROMPT, build_user_message, retrieve

QUESTION = "What is the mid-sem weightage in CS F213?"

early_reply, chunks, used_question = retrieve(QUESTION, None)
messages = [
    {"role": "system", "content": SYSTEM_PROMPT},
    {"role": "user", "content": build_user_message(used_question, chunks)},
]

for model in [DEFAULT_MODEL] + FALLBACK_MODELS:
    start = time.perf_counter()
    first_word = None
    text = ""
    try:
        stream = client.chat.completions.create(
            model=model, messages=messages, temperature=0, max_tokens=500, stream=True)
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                if first_word is None:
                    first_word = time.perf_counter() - start
                text += chunk.choices[0].delta.content
        total = time.perf_counter() - start
        first = f"{first_word:.1f}s" if first_word is not None else "no text"
        print(f"{model}\n   first word {first} · total {total:.1f}s\n   {text[:150]}\n")
    except Exception as error:
        print(f"{model}\n   ERROR {type(error).__name__}: {str(error)[:150]}\n")