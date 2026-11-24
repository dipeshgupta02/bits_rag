import os

from dotenv import load_dotenv
from openai import APIError, OpenAI

load_dotenv()  # read LLM_BASE_URL, LLM_API_KEY, LLM_MODEL, LLM_FALLBACK_MODELS from .env

client = OpenAI(
    base_url=os.environ["LLM_BASE_URL"],
    api_key=os.environ["LLM_API_KEY"],
    max_retries=1,   # retry a busy model once, then move on to the next one
)
DEFAULT_MODEL = os.environ.get("LLM_MODEL")

# Backup models, comma-separated in .env, tried in order if the main one fails
FALLBACK_MODELS = [m.strip() for m in os.environ.get("LLM_FALLBACK_MODELS", "").split(",") if m.strip()]


class LLMUnavailableError(Exception):
    """Every model failed before sending any text."""


def models_to_try(model=None):
    """A named model -> only that one. Otherwise the default, then the backups."""
    return [model] if model else [DEFAULT_MODEL] + FALLBACK_MODELS


def build_messages(system_prompt, user_message):
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message},
    ]


def ask_llm(system_prompt, user_message, model=None):
    """Send one question to the LLM and return its whole reply as text."""
    last_error = None
    for current_model in models_to_try(model):
        try:
            response = client.chat.completions.create(
                model=current_model,
                messages=build_messages(system_prompt, user_message),
                temperature=0,      # 0 = same question, (almost) same answer: no creativity
                max_tokens=500,     # keep answers short (and cheap)
            )
            return (response.choices[0].message.content or "").strip()
        except APIError as error:
            print(f"  (model {current_model} failed: {error} -> trying next)")
            last_error = error
    return f"[LLM error: all models failed. Last error: {last_error}]"


def stream_llm(system_prompt, user_message, model=None):
    """Like ask_llm, but hands back the reply piece by piece, as it is being written."""
    last_error = None
    for current_model in models_to_try(model):
        started = False
        try:
            stream = client.chat.completions.create(
                model=current_model,
                messages=build_messages(system_prompt, user_message),
                temperature=0,
                max_tokens=500,
                stream=True,        # send text as soon as it is generated
            )
            for event in stream:
                if event.choices and event.choices[0].delta.content:
                    started = True
                    yield event.choices[0].delta.content
            return                  # finished successfully
        except APIError as error:
            if started:
                # Half an answer was already shown: don't start a second one from another model
                yield "\n\n[The answer was cut off. Please try again.]"
                return
            print(f"  (model {current_model} failed: {error} -> trying next)")
            last_error = error
    raise LLMUnavailableError(str(last_error))