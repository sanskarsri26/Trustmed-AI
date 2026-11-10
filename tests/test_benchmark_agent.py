"""Behavioral tests runnable with unittest, without models or third-party dependencies."""

import copy
import unittest

from trustmed.evaluation.benchmark_agent import (
    EvaluationAgent,
    check_leakage,
    import_benchmark,
    run_system,
)
from trustmed.evaluation.paired import paired_retrieval_deltas


def question(key="q1", text="Synthetic test question alpha?"):
    return {
        "id": key,
        "question": text,
        "dataset": "synthetic",
        "split": "test",
        "source": "unit test fixture",
        "label": "yes",
        "relevant_document_ids": ["d1", "d2"],
    }


def prediction(key="q1"):
    return {
        "question_id": key,
        "system": "example",
        "predicted_label": "yes",
        "retrieved_document_ids": ["irrelevant", "d1"],
        "confidence": 0.8,
    }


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

    def test_graded_ranking_metrics_and_retrieval_only_label_coverage(self):
        q = question()
        q["relevance_grades"] = {"d1": 2, "d2": 1}
        p = prediction()
        del p["predicted_label"]
        scores = metrics(self.agent.evaluate([q], [p]))
        self.assertNotIn("label_accuracy", scores)
        self.assertEqual(scores["hit@1"]["value"], 0)
        self.assertEqual(scores["map@3"]["value"], 0.25)
        self.assertAlmostEqual(
            scores["ndcg@3"]["value"], (3 / 1.584962500721156) / (3 + 1 / 1.584962500721156)
        )
        q["relevance_grades"]["d2"] = 0
        with self.assertRaises(ValueError):
            self.agent.evaluate([q], [p])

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
            self.agent.evaluate(
                [question(), question("q2", "Another synthetic question?")], [prediction()]
            )
        with self.assertRaises(ValueError):
            self.agent.evaluate([question()], [prediction(), prediction()])

    def test_failures_count_toward_accuracy(self):
        q2 = question("q2", "Another synthetic question?")
        failed = {"system": "example", "question_id": "q2", "error": "TimeoutError"}
        scores = metrics(self.agent.evaluate([question(), q2], [prediction(), failed]))
        self.assertEqual(scores["label_accuracy"]["value"], 0.5)
        self.assertEqual(scores["failure_rate"]["value"], 0.5)

    def test_all_failed_answer_task_still_scores_label_accuracy(self):
        failed = {
            "system": "answerer",
            "question_id": "q1",
            "error": "TimeoutError",
            "run_config": {"task": "answer"},
        }
        scores = metrics(self.agent.evaluate([question()], [failed]))
        self.assertEqual(scores["label_accuracy"]["value"], 0)

    def test_no_gold_crosses_adapter_boundary_and_errors_are_preserved(self):
        observed = []

        def adapter(request):
            observed.append(request)
            raise RuntimeError("private error text")

        result = run_system([question()], adapter, "base_llm", {"model": "fixture"}, [])
        self.assertEqual(set(observed[0]), {"question", "options"})
        self.assertEqual(result[0]["error"], "RuntimeError")
        self.assertNotIn("private error text", str(result))

    def test_claims_and_citations_have_different_denominators(self):
        p = prediction()
        p.update(
            claims=[
                {"id": "c1", "text": "Synthetic claim one", "citation_ids": ["e1", "e2"]},
                {"id": "c2", "text": "Synthetic claim two", "citation_ids": []},
            ],
            evidence_ids=["e1", "e2"],
            review={
                "reviewer": "tester",
                "method": "human",
                "claims": {"c1": "supported", "c2": "unverifiable"},
                "hallucinated_claim_ids": [],
                "citation_links": [
                    {"claim_id": "c1", "evidence_id": "e1", "supports": True},
                    {"claim_id": "c1", "evidence_id": "e2", "supports": False},
                ],
            },
        )
        scores = metrics(self.agent.evaluate([question()], [p]))
        self.assertEqual(scores["citation_precision"]["value"], 0.5)
        self.assertEqual(scores["citation_completeness"]["value"], 0.5)
        self.assertEqual(scores["unsupported_claim_rate"]["value"], 0.5)
        self.assertEqual(scores["hallucinated_claim_rate"]["value"], 0)
        p["review"]["claims"].pop("c2")
        with self.assertRaises(ValueError):
            self.agent.evaluate([question()], [p])

    def test_empty_claims_do_not_score_perfect_grounding(self):
        p = prediction()
        p.update(
            claims=[],
            review={"reviewer": "tester", "method": "human", "claims": {}, "citation_links": []},
        )
        self.assertNotIn("supported_claim_rate", metrics(self.agent.evaluate([question()], [p])))

    def test_calibration_is_for_confidence_not_trustscore(self):
        p = prediction()
        p["trustscore"] = 0.99
        scores = metrics(self.agent.evaluate([question()], [p]))
        self.assertAlmostEqual(scores["confidence_brier"]["value"], 0.04)
        self.assertAlmostEqual(scores["confidence_ece_10_bins"]["value"], 0.2)
        self.assertIsNone(scores["trustscore_evidence_pearson"]["value"])

    def test_numeric_validation(self):
        for value in [float("nan"), -1, float("inf"), True]:
            p = prediction()
            p["latency_ms"] = value
            with self.assertRaises(ValueError):
                self.agent.evaluate([question()], [p])

    def test_leakage_and_corpus_mismatch(self):
        self.assertEqual(
            check_leakage([question()], [{"text": "Synthetic TEST question alpha!"}])["status"],
            "REVIEW",
        )
        with self.assertRaises(ValueError):
            check_leakage(
                [question()], [{"text": "unrelated", "metadata": {"evaluation_only": True}}]
            )
        with self.assertRaises(ValueError):
            self.agent.evaluate([question()], [prediction()], corpus=[])

    def test_importers_and_original_medmcqa_indexing(self):
        hs = import_benchmark(
            [{"question": "Synthetic consumer question?"}], "healthsearchqa", "held_out", "fixture"
        )
        self.assertNotIn("label", hs[0])
        mc = {
            "question": "Synthetic exam question?",
            "cop": 1,
            "opa": "first",
            "opb": "second",
            "opc": "third",
            "opd": "fourth",
        }
        self.assertEqual(import_benchmark([mc], "medmcqa", "dev", "fixture")[0]["label"], "A")
        mc["cop"] = 0
        with self.assertRaises(ValueError):
            import_benchmark([mc], "medmcqa", "dev", "fixture")

    def test_reproducible_reports_and_separate_dataset_groups(self):
        q2 = question("q2", "Second synthetic question?")
        p2 = prediction("q2")
        p2["predicted_label"] = "no"
        report = self.agent.evaluate([question(), q2], [prediction(), p2])
        self.assertEqual(report, self.agent.evaluate([question(), q2], [prediction(), p2]))
        changed = copy.deepcopy(q2)
        changed["dataset"] = "pubmedqa"
        self.assertEqual(
            len(self.agent.evaluate([question(), changed], [prediction(), p2])["groups"]), 2
        )

    def test_paired_differences_count_failed_queries_as_zero(self):
        questions = [question(), question("q2", "Second synthetic question?")]
        good = prediction()
        good["system"] = "a"
        second = prediction("q2")
        second["system"] = "a"
        second["retrieved_document_ids"] = ["d1"]
        other = prediction()
        other["system"] = "b"
        failed = {"system": "b", "question_id": "q2", "error": "TimeoutError"}
        report = self.agent.evaluate(questions, [good, second, other, failed])
        deltas = paired_retrieval_deltas(questions, report, ("recall@1",), seed=1, samples=50)
        self.assertEqual(len(deltas), 1)
        self.assertEqual(deltas[0]["delta_a_minus_b"], 0.25)
        self.assertEqual(deltas[0]["n"], 2)


if __name__ == "__main__":
    unittest.main()
