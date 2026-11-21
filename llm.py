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


def ask_llm(system_prompt, user_message, model=None):
    """Send one question to the LLM and return its reply as text.

    If a specific model is given, only that model is tried (used when comparing models).
    Otherwise: the default model first, then each fallback model.
    """
    models_to_try = [model] if model else [DEFAULT_MODEL] + FALLBACK_MODELS
    last_error = None

    for current_model in models_to_try:
        try:
            response = client.chat.completions.create(
                model=current_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                temperature=0,      # 0 = same question, (almost) same answer: no creativity
                max_tokens=500,     # keep answers short (and cheap)
            )
            return (response.choices[0].message.content or "").strip()
        except APIError as error:
            print(f"  (model {current_model} failed: {error} -> trying next)")
            last_error = error

    return f"[LLM error: all models failed. Last error: {last_error}]"