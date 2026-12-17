import os
import queue
import threading

from dotenv import load_dotenv
from openai import APIError, OpenAI

load_dotenv()  # read LLM_BASE_URL, LLM_API_KEY, LLM_MODEL, LLM_FALLBACK_MODELS from .env

client = OpenAI(
    base_url=os.environ["LLM_BASE_URL"],
    api_key=os.environ["LLM_API_KEY"],
    max_retries=0,   # don't wait and retry a busy model: move straight to the next one
    timeout=60,      # network safety net; our own stopwatch below is stricter
)
DEFAULT_MODEL = os.environ.get("LLM_MODEL")

# Backup models, comma-separated in .env, tried in order if the main one fails
FALLBACK_MODELS = [m.strip() for m in os.environ.get("LLM_FALLBACK_MODELS", "").split(",") if m.strip()]

# Our own stopwatch. OpenRouter keeps a slow request "alive" with tiny keep-alive signals,
# so normal network timeouts never fire. These limits do.
FIRST_WORD_SECONDS = 15   # a streaming model must START answering within this time
STALL_SECONDS = 20        # ...and never go silent for longer than this mid-answer
FULL_ANSWER_SECONDS = 45  # a non-streaming answer (ask_llm) must be complete within this time


class LLMUnavailableError(Exception):
    """Every model failed (or was too slow) before sending any text."""


def models_to_try(model=None):
    """A named model -> only that one. Otherwise the default, then the backups."""
    return [model] if model else [DEFAULT_MODEL] + FALLBACK_MODELS


def build_messages(system_prompt, user_message):
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message},
    ]


def call_with_deadline(seconds, function, **kwargs):
    """Run function(**kwargs) in a helper thread; give up if it takes longer than `seconds`."""
    result = {}

    def run():
        try:
            result["value"] = function(**kwargs)
        except Exception as error:   # hand the error back to the caller
            result["error"] = error

    helper = threading.Thread(target=run, daemon=True)
    helper.start()
    helper.join(seconds)
    if helper.is_alive():
        raise TimeoutError(f"no answer within {seconds} s")
    if "error" in result:
        raise result["error"]
    return result["value"]


def ask_llm(system_prompt, user_message, model=None):
    """Return the whole answer as one string (used by tests and evaluation scripts)."""
    errors = []
    for current_model in models_to_try(model):
        try:
            response = call_with_deadline(
                FULL_ANSWER_SECONDS,
                client.chat.completions.create,
                model=current_model,
                messages=build_messages(system_prompt, user_message),
                temperature=0,      # same question -> same answer
                max_tokens=500,     # keep answers short (and cheap)
            )
            text = response.choices[0].message.content
            if text:
                return text
            errors.append(f"{current_model}: empty answer")
        except (APIError, TimeoutError) as error:
            errors.append(f"{current_model}: {error}")
    raise LLMUnavailableError("; ".join(errors))


def read_stream(model, system_prompt, user_message, pieces):
    """Runs in a helper thread: reads the model's stream and puts each piece into the queue."""
    try:
        stream = client.chat.completions.create(
            model=model,
            messages=build_messages(system_prompt, user_message),
            temperature=0,
            max_tokens=500,
            stream=True,
        )
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                pieces.put(("text", chunk.choices[0].delta.content))
        pieces.put(("done", None))
    except Exception as error:
        pieces.put(("error", error))


def stream_llm(system_prompt, user_message, model=None):
    """Yield the answer piece by piece. A model that is too slow to start is skipped."""
    errors = []
    for current_model in models_to_try(model):
        pieces = queue.Queue()
        threading.Thread(target=read_stream, daemon=True,
                         args=(current_model, system_prompt, user_message, pieces)).start()
        sent_any = False
        while True:
            try:
                kind, value = pieces.get(timeout=STALL_SECONDS if sent_any else FIRST_WORD_SECONDS)
            except queue.Empty:
                if sent_any:
                    return                      # went silent mid-answer: keep what we have
                errors.append(f"{current_model}: no answer within {FIRST_WORD_SECONDS} s")
                break                           # try the next model
            if kind == "text":
                sent_any = True
                yield value
            elif kind == "done":
                if sent_any:
                    return
                errors.append(f"{current_model}: empty answer")
                break
            else:                               # "error"
                if sent_any:
                    return
                errors.append(f"{current_model}: {value}")
                break
    raise LLMUnavailableError("; ".join(errors))