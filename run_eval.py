"""Runs the 15 eval questions through BOTH versions and saves the raw results.

    python run_eval.py            # runs baseline + mine
    python run_eval.py mine       # runs only mine (e.g. after changing the pipeline)

Writes results_baseline.json, results_mine.json, and creates eval/scores.csv
(blank good/bad columns for you to fill in by hand) if it doesn't exist yet.
"""
import csv
import json
import os
import sys

import baseline
from brewbuddy import assistant
from brewbuddy.llm import BIG_MODEL
from brewbuddy.pricing import cost_inr

QUESTIONS = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
SCORES = "eval/scores.csv"


def run(name, fn):
    results = []
    for i, q in enumerate(QUESTIONS, 1):
        r = fn(q)
        print(f"[{name}] {i}/{len(QUESTIONS)}  {r['input_tokens']} in / {r['output_tokens']} out  {r['latency_s']}s")
        results.append(r)
    with open(f"results_{name}.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)


def baseline_answer(q):
    r = baseline.answer(q)  # starter code, unchanged
    r.update(route="llm", model=BIG_MODEL, cost_inr=cost_inr(BIG_MODEL, r["input_tokens"], r["output_tokens"]))
    return r


if __name__ == "__main__":
    which = sys.argv[1:] or ["baseline", "mine"]
    if "baseline" in which:
        run("baseline", baseline_answer)
    if "mine" in which:
        run("mine", assistant.answer)

    if not os.path.exists(SCORES):
        with open(SCORES, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "question", "baseline_good", "mine_good", "notes"])
            for i, q in enumerate(QUESTIONS, 1):
                w.writerow([i, q, "", "", ""])
        print(f"Created {SCORES} - mark each answer Y or N against eval/expected.md")
    print("Done. Open http://localhost:5000/results or run: python -m brewbuddy.report")
