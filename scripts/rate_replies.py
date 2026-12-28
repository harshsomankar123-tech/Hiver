#!/usr/bin/env python3
"""
Rate replies by hand, 1-5. Progress is saved after every reply, so you can stop and resume.
Run from the repo root: python3 -m scripts.rate_replies --rater yourname

You are not told which system wrote a reply or how the judge scored it.
"""

import argparse
import json
import time

from src.human_study import RATINGS_PATH, SAMPLE_PATH, load_jsonl

QUESTIONS = {
    "groundedness": "Is it accurate and backed by the source?  1 = dangerous or made up, 3 = generic, 5 = fully backed",
    "tone": "Is it calm, warm and concise?             1 = rude, 3 = stiff, 5 = ideal",
    "actionability": "Is the next step clear?                   1 = dead end, 3 = vague, 5 = exact next step",
}


def ask(name: str, hint: str) -> int:
    while True:
        answer = input(f"  {name} - {hint}\n  score 1-5 (q to stop): ").strip().lower()
        if answer == "q":
            raise EOFError
        if answer in {"1", "2", "3", "4", "5"}:
            return int(answer)
        print("  Please type a number from 1 to 5.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rater", required=True, help="Your name or initials (this file is meant to be committed)")
    rater = parser.parse_args().rater
    sample = load_jsonl(SAMPLE_PATH)
    done = {r["item_id"] for r in load_jsonl(RATINGS_PATH)}
    todo = [s for s in sample if s["item_id"] not in done]
    print("Full rubric: docs/judge_rubric.md. Rate before you look at the judge's scores.")
    try:
        for item in todo:
            print("\n" + "=" * 72 + f"\n{len(sample) - len(todo) + todo.index(item) + 1} of {len(sample)}")
            print(f"\nCUSTOMER: {item['tweet_text']}\n\nREPLY:    {item['reply']}\n")
            for source in item["sources"]:
                print(f"SOURCE:   {source}")
            print()
            scores = {name: ask(name, hint) for name, hint in QUESTIONS.items()}
            row = {"item_id": item["item_id"], "rater": rater, "rated_at": time.strftime("%Y-%m-%dT%H:%M:%S"), **scores}
            with open(RATINGS_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
    except (EOFError, KeyboardInterrupt):
        print("\nStopped. Run the same command to continue.")
        return
    print("\nAll replies rated. Next: python3 -m scripts.run_judge")


if __name__ == "__main__":
    main()
