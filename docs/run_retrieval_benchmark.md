# Run the retrieval benchmark

The repository includes a frozen **development** set of 13 questions about five
MedlinePlus articles. Document judgments are in
`data/eval/dev_retrieval_questions.jsonl`; versioned section judgments are in
`data/eval/dev_retrieval_judgments_v2.jsonl`. The set is small and was used during
development, so it is not a held-out medical QA benchmark.

Use the [README setup](../README.md#run-the-evaluations) and run from the repo
root. The commands below fetch the five configured live pages and create a
fresh report directory:

```sh
python scripts/ingest_medlineplus.py
python scripts/clean_documents.py
python scripts/chunk_documents.py --input data/cleaned/medlineplus_documents.jsonl
python scripts/run_retrieval_benchmark.py \
  --systems bm25 dense hybrid \
  --output data/reports/retrieval-run-001
```

Use `--systems bm25` for a CPU-only lexical run without loading the dense model.
The first dense run downloads the configured public model. Keep the raw, cleaned,
and chunk JSONL files for any result you intend to compare or publish. Source
pages can change; the report records the SHA-256 of each input file and the
resolved dense model information. Use a new output directory for each run.
If the corpus has already been prepared, start at `run_retrieval_benchmark.py`.
The local measured [2026-11-10 development run](benchmark_run_2026_11_10.md)
used five documents and 35 chunks; repeating live ingestion may change results.

The run directory contains:

| File | Contents |
| --- | --- |
| `questions.jsonl` | Canonical questions and document-ID judgments for this corpus |
| `predictions.jsonl` | Full retrieved document rankings and evidence for each system/question |
| `report.json` | Document and section scores, coverage, per-question results, leakage findings, and input hashes |

The report also includes paired differences for selected document metrics,
computed by resampling the same question IDs for each pair of systems. These
intervals describe this development set and are not a clinical generalization.

Document `precision@K` and `recall@K` count unique document IDs. Section scores
count unique document-title/section-title pairs. `reciprocal_rank_observed` is
measured only over the retrieved ranking. Questions without section judgments are
excluded from section means, with coverage reported. Failed retrievals count as
zero in the report's `all_queries` retrieval view.

The benchmark runner checks that section labels still match the frozen question
and document judgments before scoring. It also rejects empty corpora, duplicate
documents, orphaned chunks, and output paths already in use. The existing
evaluator's leakage preflight flags exact question overlap for review and blocks
explicit answer-key contamination. A preflight pass does not prove a corpus is
free of all leakage.

For an external held-out **retrieval** test, use the
[NFCorpus guide](nfcorpus_benchmark.md). The proposed HealthSearchQA/PubMedQA
answer benchmarks require answer-producing systems and independent judgments;
see [evaluation_agent.md](evaluation_agent.md). This 13-question set cannot
support claims about general medical answer quality or clinical safety.
