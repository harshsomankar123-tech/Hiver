"""Tests for the LLM judge, the agreement study and the test data."""

import json
import os
import re
import tempfile
import unittest
from unittest.mock import patch

from scripts.build_rating_sample import build
from src.human_study import cohens_kappa, load_jsonl, pearson_r, run_alignment_study
from src.judge import LLMJudge
from src.llm_client import LLMClient, LLMError

GOOD = {"critique": "ok", "groundedness": 4, "tone": 5, "actionability": 3}


class FakeClient:
    def __init__(self, result):
        self.result = result

    def complete_json(self, system_prompt, user_message):
        self.system_prompt, self.user_message = system_prompt, user_message
        return self.result


class TestJudge(unittest.TestCase):
    def test_model_gets_rubric_reply_and_sources(self):
        client = FakeClient(GOOD)
        self.assertEqual(LLMJudge(client).score("hot phone", "Unplug it", ["Source text"]), GOOD)
        self.assertIn("Actionability", client.system_prompt)
        self.assertEqual(json.loads(client.user_message),
                         {"customer_message": "hot phone", "SOURCES": ["Source text"], "reply": "Unplug it"})

    def test_invalid_scores_are_rejected(self):
        for bad in (0, 6, "5", 4.5, True, None):
            with self.subTest(bad=bad), self.assertRaises(LLMError):
                LLMJudge(FakeClient({**GOOD, "tone": bad})).score("t", "r", [])

    def test_no_key_and_network_failure_raise(self):
        client = LLMClient()
        client.provider = None
        with self.assertRaises(LLMError):
            LLMJudge(client).score("t", "r", [])
        client.provider, client.gemini_key = "gemini", "test"
        with patch("urllib.request.urlopen", side_effect=TimeoutError), self.assertRaises(LLMError):
            LLMJudge(client).score("t", "r", [])


class TestAgreement(unittest.TestCase):
    def test_kappa_known_values(self):
        self.assertEqual(cohens_kappa([1, 2, 3], [1, 2, 3]), 1.0)
        self.assertEqual(cohens_kappa([1, 1, 2, 2], [1, 2, 1, 2]), 0.0)
        self.assertEqual(cohens_kappa([1, 1, 2, 2], [1, 1, 2, 1]), 0.5)

    def test_undefined_is_none_not_perfect(self):
        self.assertIsNone(cohens_kappa([5, 5], [5, 5]))
        self.assertIsNone(pearson_r([5, 5], [5, 5]))

    def test_study_not_run_without_ratings(self):
        self.assertEqual(run_alignment_study("missing", "missing")["status"], "not_run")

    def test_study_uses_only_shared_items(self):
        with tempfile.TemporaryDirectory() as d:
            h, j = os.path.join(d, "h"), os.path.join(d, "j")
            with open(h, "w") as f:
                f.writelines(json.dumps({"item_id": i, "rater": "x", **GOOD}) + "\n" for i in "ab")
            with open(j, "w") as f:
                f.write(json.dumps({"item_id": "a", "judge_model": "m", **GOOD, "tone": 3}) + "\n")
            result = run_alignment_study(h, j)
        self.assertEqual(result["sample_size"], 1)
        self.assertEqual(result["per_dimension"]["tone"]["within_1_point_pct"], 0.0)


class TestData(unittest.TestCase):
    def test_cases_are_unique(self):
        texts = [re.sub(r"[^a-z0-9]", "", c["tweet_text"].lower()) for c in load_jsonl("data/golden_eval_set.jsonl")]
        self.assertEqual(len(texts), len(set(texts)))

    def test_rating_sample_is_reproducible_and_has_no_scores(self):
        sample = build()
        self.assertEqual(sample, build())
        self.assertEqual(len({s["item_id"] for s in sample}), 50)
        self.assertFalse(any("score" in key for s in sample for key in s))


if __name__ == "__main__":
    unittest.main()
