"""Behavioral tests runnable with unittest, without models or third-party dependencies."""

import copy
import unittest

from trustmed.evaluation.benchmark_agent import (
    EvaluationAgent,
    check_leakage,
    import_benchmark,
    run_system,
)


def question(key="q1", text="Synthetic test question alpha?"):
    return {"id": key, "question": text, "dataset": "synthetic", "split": "test",
            "source": "unit test fixture", "label": "yes", "relevant_document_ids": ["d1", "d2"]}


def prediction(key="q1"):
    return {"question_id": key, "system": "example", "predicted_label": "yes",
            "retrieved_document_ids": ["irrelevant", "d1"], "confidence": 0.8}


def metrics(report):
    return report["groups"][0]["metrics"]


class BenchmarkAgentTests(unittest.TestCase):
    def setUp(self):
        self.agent = EvaluationAgent(bootstrap_samples=50)

    def test_retrieval_uses_unique_ids_and_unfilled_slots(self):
        scores = metrics(self.agent.evaluate([question()], [prediction()]))
        self.assertEqual(scores["precision@3"]["value"], 1 / 3)
        self.assertEqual(scores["recall@3"]["value"], 0.5)
        self.assertEqual(scores["reciprocal_rank_observed"]["value"], 0.5)

    def test_unjudged_is_not_a_perfect_score(self):
        q = question()
        del q["relevant_document_ids"]
        del q["label"]
        scores = metrics(self.agent.evaluate([q], [prediction()]))
        self.assertNotIn("precision@1", scores)
        self.assertNotIn("supported_claim_rate", scores)
        self.assertIsNone(scores["confidence_ece_10_bins"]["value"])

    def test_full_grid_required(self):
        with self.assertRaises(ValueError):
            self.agent.evaluate([question(), question("q2", "Another synthetic question?")], [prediction()])
        with self.assertRaises(ValueError):
            self.agent.evaluate([question()], [prediction(), prediction()])
