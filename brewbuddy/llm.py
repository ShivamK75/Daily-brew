"""Single place where we talk to the LLM provider.

Uses the OpenAI SDK as a generic client: Groq, Gemini, OpenAI and Anthropic all
expose OpenAI-compatible endpoints, so switching provider = editing .env only.
"""
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(override=True)  # .env wins, so edits apply on the next (re)start

BIG_MODEL = os.getenv("BIG_MODEL", "openai/gpt-oss-120b")
MAX_OUTPUT_TOKENS = 400  # same cap for baseline and mine, so the comparison is fair
# gpt-oss models "think" before answering; those hidden tokens count toward max_tokens and are billed
# as output. Low effort keeps short FAQ answers from being cut off.
REASONING_EFFORT = os.getenv("REASONING_EFFORT", "low")

_client = None


def _get_client():
    global _client
    if _client is None:
        key = os.getenv("LLM_API_KEY")
        if not key or key == "your-key-here":
            raise RuntimeError("LLM_API_KEY is not set. Copy .env.example to .env and add your key.")
        # max_retries handles free-tier rate limits (HTTP 429) with backoff.
        _client = OpenAI(base_url=os.getenv("LLM_BASE_URL"), api_key=key, max_retries=5)
    return _client


def call_llm(system, user, model=None):
    """Returns (answer_text, input_tokens, output_tokens) using the provider's own token counts."""
    resp = _get_client().chat.completions.create(
        model=model or BIG_MODEL,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}],
        temperature=0,  # deterministic-ish, so reruns are comparable
        max_tokens=MAX_OUTPUT_TOKENS,
        **({"reasoning_effort": REASONING_EFFORT} if "gpt-oss" in (model or BIG_MODEL) else {}),
    )
    return ((resp.choices[0].message.content or "").strip(),
            resp.usage.prompt_tokens,
            resp.usage.completion_tokens)
