""""Mine": the cheaper Brew Buddy pipeline. One change from the baseline: retrieval.

    question
      -> BM25: pick the 3 most relevant KB entries
      -> same big model and same prompt as the baseline, but with only those entries

Everything else (model, prompt, settings) is identical to baseline.py, so any saving
comes from retrieval alone.
"""
import time

from brewbuddy.kb import load_entries
from brewbuddy.llm import BIG_MODEL, call_llm
from brewbuddy.pricing import cost_inr
from brewbuddy.retriever import BM25

TOP_K = 3

# Same wording as the baseline prompt.
SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you
are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""

_retriever = BM25(load_entries())


def answer(question):
    start = time.time()
    hits = _retriever.search(question, top_k=TOP_K)
    # If nothing matches, the model gets an empty KB and (per the prompt) says it isn't sure.
    kb_text = "\n".join(f"- [{e['id']}] {e['text']}" for e, _ in hits) or "(no matching entries)"
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb_text), question, model=BIG_MODEL)

    return {
        "question": question,
        "route": "llm",
        "kb_ids": [e["id"] for e, _ in hits],
        "model": BIG_MODEL,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        # Latency is the whole pipeline (retrieval + LLM), not just the LLM call.
        "latency_s": round(time.time() - start, 2),
        "cost_inr": cost_inr(BIG_MODEL, tok_in, tok_out),
    }
