#!/usr/bin/env python3
"""
Scores the rating sample with the LLM judge, then reports agreement with the human ratings.
Run from the repo root: python3 -m scripts.run_judge [--delay 6]

Makes one API call per reply (50 in total). Finished scores are saved and skipped on a re-run.
"""

import argparse
import json
import time

from src.human_study import JUDGE_PATH, SAMPLE_PATH, load_jsonl, run_alignment_study
from src.judge import LLMJudge
from src.llm_client import LLMError


def score_with_retry(judge, item, attempts=3, wait=15):
    for attempt in range(attempts):
        try:
            return judge.score(item["tweet_text"], item["reply"], item["sources"])
        except LLMError:
            if attempt == attempts - 1:
                raise
            time.sleep(wait * (attempt + 1))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--delay", type=float, default=0, help="Seconds between calls, for rate-limited API plans")
    delay = parser.parse_args().delay
    judge = LLMJudge()
    if not judge.client.is_configured():
        raise SystemExit("No API key set. Add GEMINI_API_KEY or OPENAI_API_KEY to .env")
    model = judge.client.judge_model()
    existing = load_jsonl(JUDGE_PATH)
    if any(r["judge_model"] != model for r in existing):
        raise SystemExit(f"{JUDGE_PATH} has scores from another model. Move it away before judging with {model}.")
    done = {r["item_id"] for r in existing}
    todo = [s for s in load_jsonl(SAMPLE_PATH) if s["item_id"] not in done]
    for n, item in enumerate(todo, 1):
        try:
            scores = score_with_retry(judge, item)
        except LLMError as e:
            raise SystemExit(f"Stopped at reply {n} of {len(todo)}: {e}. Finished scores are saved; re-run to continue.")
        with open(JUDGE_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps({"item_id": item["item_id"], "judge_model": model, **scores}, ensure_ascii=False) + "\n")
        print(f"  judged {n}/{len(todo)}")
        time.sleep(delay)
    print(json.dumps(run_alignment_study(), indent=2))


if __name__ == "__main__":
    main()
