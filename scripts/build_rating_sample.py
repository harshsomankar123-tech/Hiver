#!/usr/bin/env python3
"""
Picks 50 replies for a person and the LLM judge to score independently.
Run from the repo root: python3 -m scripts.build_rating_sample [--live]

Contains replies only, never scores. item_id is a hash of the content, so old
ratings can't be matched to a reply that has since changed.
"""

import argparse
import hashlib
import json
import random

from src.agent import SupportAgent
from src.baselines import Baseline0Trivial, Baseline1Simple
from src.human_study import SAMPLE_PATH, load_jsonl

MIX = {"baseline_0": 10, "baseline_1": 15, "agent": 25}


def build(live: bool = False, seed: int = 42):
    systems = {"baseline_0": Baseline0Trivial(), "baseline_1": Baseline1Simple(), "agent": SupportAgent(use_llm=live)}
    corpus = {r["resolution_id"]: r["brand_reply"] for r in load_jsonl("data/historical_resolutions.jsonl")}
    labels = [name for name, count in MIX.items() for _ in range(count)]
    rng = random.Random(seed)
    rng.shuffle(labels)
    cases = rng.sample(load_jsonl("data/golden_eval_set.jsonl"), len(labels))

    items = []
    for case, system in zip(cases, labels):
        resp = systems[system].respond(case["example_id"], case["tweet_text"])
        if live and system == "agent" and resp.reply_source != "llm":
            raise SystemExit("The LLM call failed, so the sample would mix live and template replies. Nothing written.")
        key = "\x1f".join([system, case["tweet_text"], resp.draft_reply])
        items.append({
            "item_id": hashlib.sha256(key.encode("utf-8")).hexdigest()[:12],
            "example_id": case["example_id"],
            "system": system,
            "reply_source": resp.reply_source,
            "tweet_text": case["tweet_text"],
            "reply": resp.draft_reply,
            "sources": [corpus[i] for i in resp.retrieved_resolutions],
        })
    return items


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Use LLM-written agent replies (needs an API key)")
    rows = build(parser.parse_args().live)
    with open(SAMPLE_PATH, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Wrote {len(rows)} replies to {SAMPLE_PATH}")
