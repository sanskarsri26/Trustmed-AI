# Retrieval benchmark run — 2026-11-10

The fresh MedlinePlus ingestion produced five documents and 35 chunks. The frozen
13-question development set was evaluated with BM25, dense retrieval, and RRF
hybrid. All 39 system/question retrievals completed. Section scores cover 11 of
13 questions (84.6%); two questions have no section judgment.

| Measure | BM25 | Dense | Hybrid |
| --- | ---: | ---: | ---: |
| Document precision@1 | 0.6923 | 1.0000 | 0.9231 |
| Document recall@1 | 0.6538 | 0.9615 | 0.8846 |
| Document observed MRR | 0.8462 | 1.0000 | 0.9615 |
| Section precision@1 | 0.3636 | 0.9091 | 0.6364 |
| Section observed MRR | 0.5541 | 0.9318 | 0.7251 |

Dense was strongest on these frozen questions. Document recall@3 and recall@5
were 1.0 for all three systems; with five documents, those cutoffs provide
little discrimination. This is retrieval performance on a small development
set, not answer correctness or clinical validation.

The run used Python 3.12.14, sentence-transformers 5.7.0, PyTorch 2.15.0, and
the pinned model revision `d51b22a1dfa8184e9258074e56e2875e50612dca` on CPU.
The generated `data/reports/benchmark_2026_11_10_final/report.json` contains
the full configuration, input hashes, per-question scores, model information,
coverage, and bootstrap intervals. Generated corpus and reports are ignored by
Git; keep them together to reproduce this exact run. The leakage preflight
reported one REVIEW finding for an exact question/heading overlap and no FAIL
finding. It does not establish absence of all leakage.

See [run_retrieval_benchmark.md](run_retrieval_benchmark.md) for commands and
input requirements.
