"""Builds the Baseline vs Mine table from the saved results + manual scores.

    python -m brewbuddy.report     # prints the markdown table for the README
"""
import csv
import json
import os

from brewbuddy.llm import BIG_MODEL
from brewbuddy.pricing import cost_inr


def _load(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_scores(path="eval/scores.csv"):
    """Returns {question_number: {"baseline": "Y"/"N"/"", "mine": ...}}."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return {int(r["id"]): {"baseline": r["baseline_good"].strip().upper(),
                               "mine": r["mine_good"].strip().upper(),
                               "notes": r.get("notes", "")}
                for r in csv.DictReader(f)}


def summarize(rows, version, scores):
    n = len(rows)
    for r in rows:  # baseline rows from older runs may lack cost; recompute the same way
        if "cost_inr" not in r:
            r["cost_inr"] = cost_inr(r.get("model", BIG_MODEL), r["input_tokens"], r["output_tokens"])
    marks = [scores.get(i, {}).get(version, "") for i in range(1, n + 1)]
    scored = all(m in ("Y", "N") for m in marks)
    return {
        "version": version,
        "n": n,
        "avg_in": sum(r["input_tokens"] for r in rows) / n,
        "avg_out": sum(r["output_tokens"] for r in rows) / n,
        "cost_per_1000": sum(r["cost_inr"] for r in rows) / n * 1000,
        "avg_latency": sum(r["latency_s"] for r in rows) / n,
        "llm_calls": sum(1 for r in rows if r.get("model")),
        "good": marks.count("Y") if scored else None,
    }


def build():
    """Returns (summary_rows, per_question_rows) or (None, None) if eval hasn't been run."""
    base, mine = _load("results_baseline.json"), _load("results_mine.json")
    if not base or not mine:
        return None, None
    scores = load_scores()
    summary = [summarize(base, "baseline", scores), summarize(mine, "mine", scores)]
    per_q = []
    for i, (b, m) in enumerate(zip(base, mine), 1):
        s = scores.get(i, {})
        per_q.append({"id": i, "question": b["question"], "baseline": b, "mine": m,
                      "baseline_good": s.get("baseline", ""), "mine_good": s.get("mine", ""),
                      "notes": s.get("notes", "")})
    return summary, per_q


def markdown_table(summary):
    lines = ["| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) "
             "| Avg latency (s) | Good answers (out of 15) |",
             "|---|---|---|---|---|---|"]
    for s in summary:
        good = s["good"] if s["good"] is not None else "not scored yet"
        lines.append(f"| {s['version'].title()} | {s['avg_in']:.0f} | {s['avg_out']:.0f} | "
                     f"{s['cost_per_1000']:.2f} | {s['avg_latency']:.2f} | {good} |")
    return "\n".join(lines)


if __name__ == "__main__":
    summary, _ = build()
    print(markdown_table(summary) if summary else "Run `python run_eval.py` first.")
