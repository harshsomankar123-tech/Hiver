"""
Agreement between a person's ratings and the LLM judge on the same replies.

Reads data/human_ratings.jsonl (written by scripts/rate_replies.py) and
data/judge_scores.jsonl (written by scripts/run_judge.py). If either is
missing it reports that the study has not been run.
"""

import json
import math
import os
from typing import Any, Dict, List, Optional

from src.judge import DIMENSIONS

SAMPLE_PATH = "data/rating_sample.jsonl"
RATINGS_PATH = "data/human_ratings.jsonl"
JUDGE_PATH = "data/judge_scores.jsonl"


def load_jsonl(path: str) -> List[Dict[str, Any]]:
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def cohens_kappa(a: List[int], b: List[int], quadratic: bool = False) -> Optional[float]:
    """Kappa on a 1-5 scale. None when undefined (no items, or both raters used one identical score)."""
    n = len(a)
    if n != len(b):
        raise ValueError("Rater lists differ in length")
    if n == 0:
        return None
    cats = range(1, 6)
    weight = (lambda i, j: (i - j) ** 2) if quadratic else (lambda i, j: int(i != j))
    observed = sum(weight(x, y) for x, y in zip(a, b)) / n
    expected = sum(weight(i, j) * a.count(i) * b.count(j) for i in cats for j in cats) / (n * n)
    return None if expected == 0 else round(1 - observed / expected, 4)


def pearson_r(x: List[float], y: List[float]) -> Optional[float]:
    """None when undefined (fewer than two items, or a rater never varies)."""
    n = len(x)
    if n < 2:
        return None
    mx, my = sum(x) / n, sum(y) / n
    dx, dy = math.sqrt(sum((v - mx) ** 2 for v in x)), math.sqrt(sum((v - my) ** 2 for v in y))
    if dx == 0 or dy == 0:
        return None
    return round(sum((p - mx) * (q - my) for p, q in zip(x, y)) / (dx * dy), 4)


def run_alignment_study(ratings_path: str = RATINGS_PATH, judge_path: str = JUDGE_PATH) -> Dict[str, Any]:
    ratings = {r["item_id"]: r for r in load_jsonl(ratings_path)}
    judged = {r["item_id"]: r for r in load_jsonl(judge_path)}
    ids = sorted(ratings.keys() & judged.keys())
    if not ids:
        return {"status": "not_run", "human_rated": len(ratings), "judge_scored": len(judged)}

    per_dimension = {}
    for d in DIMENSIONS:
        h, j = [ratings[i][d] for i in ids], [judged[i][d] for i in ids]
        per_dimension[d] = {
            "kappa": cohens_kappa(h, j),
            "quadratic_kappa": cohens_kappa(h, j, quadratic=True),
            "pearson_r": pearson_r(h, j),
            "exact_agreement_pct": round(100 * sum(x == y for x, y in zip(h, j)) / len(ids), 1),
            "within_1_point_pct": round(100 * sum(abs(x - y) <= 1 for x, y in zip(h, j)) / len(ids), 1),
            "mae": round(sum(abs(x - y) for x, y in zip(h, j)) / len(ids), 3),
        }
    return {
        "status": "complete",
        "sample_size": len(ids),
        "raters": sorted({ratings[i]["rater"] for i in ids}),
        "judge_models": sorted({judged[i]["judge_model"] for i in ids}),
        "per_dimension": per_dimension,
    }


if __name__ == "__main__":
    print(json.dumps(run_alignment_study(), indent=2))
