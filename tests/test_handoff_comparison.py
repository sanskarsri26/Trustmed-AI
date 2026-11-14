import json

from scripts.report_handoff_comparison import compare_handoff


def test_handoff_comparison_uses_complete_pool_and_paired_deltas(tmp_path):
    root = tmp_path / "evaluation"
    (root / "review").mkdir(parents=True)
    (root / "review/expanded_relevance_dev.csv").write_text(
        "query_id,chunk_id,expanded_relevance_label\nq,a,1\nq,b,2\n"
    )
    for version, chunk in [("baseline", "a"), ("successor", "b")]:
        directory = root / "runs" / version
        directory.mkdir(parents=True)
        (directory / "questions.jsonl").write_text(json.dumps({"id": "q"}) + "\n")
        (directory / "predictions.jsonl").write_text(
            json.dumps(
                {
                    "system": "bm25",
                    "question_id": "q",
                    "evidence": [{"chunk_id": chunk, "evidence_id": "E1"}],
                }
            )
            + "\n"
        )
    for directory, chunk in [
        (root / "baseline/corpus", "a"),
        (tmp_path / "corpus/authoritative-v2-next", "b"),
    ]:
        directory.mkdir(parents=True)
        (directory / "chunks.jsonl").write_text(
            json.dumps({"chunk_id": chunk, "text": "Passage"}) + "\n"
        )
    report = compare_handoff(tmp_path)
    assert report["pool_coverage"]["coverage"] == 1
    assert report["paired_corpus_deltas"]["bm25"]["ndcg"]["mean_delta"] > 0
    assert (
        report["systems"]["expanded/bm25"]["reviewed_by_method"]["internal_human"][
            "direct_evidence.direct_at_1"
        ]["mean"]
        == 1
    )
