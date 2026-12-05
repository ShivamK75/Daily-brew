"""Cost formula:

    cost_usd = (input_tokens  × input_price_per_million
              + output_tokens × output_price_per_million) / 1,000,000
    cost_inr = cost_usd × USD_TO_INR

Prices come from .env so they can be updated without touching code.
"""
import os

from dotenv import load_dotenv

from brewbuddy.llm import BIG_MODEL

load_dotenv(override=True)  # .env wins, so edits apply on the next (re)start


def _f(name, default):
    return float(os.getenv(name, default))


PRICES = {  # USD per 1M tokens: (input, output)
    BIG_MODEL: (_f("BIG_MODEL_INPUT_PRICE", 0.59), _f("BIG_MODEL_OUTPUT_PRICE", 0.79)),
}
USD_TO_INR = _f("USD_TO_INR", 85)


def cost_inr(model, input_tokens, output_tokens):
    """Cost of one call in ₹. model=None means no LLM call was made (cost 0)."""
    if model is None:
        return 0.0
    price_in, price_out = PRICES[model]
    usd = (input_tokens * price_in + output_tokens * price_out) / 1_000_000
    return usd * USD_TO_INR
