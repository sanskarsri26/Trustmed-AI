# Evaluation delivery record

Current local status checked on **2026-11-10**. This replaces an older delivery
note about a failed patch transfer; that note described a previous checkout and
gave instructions that do not apply to this repository's current Git history.
No remote publication or merge is claimed here.

## Implemented

- Offline evaluator with complete system/question grids, per-question records,
  failure and coverage views, corpus fingerprints, limited leakage checks,
  seeded bootstrap intervals, and paired retrieval differences.
- Importers for local HealthSearchQA, PubMedQA, MedQA, and original 1-based
  MedMCQA records; scoring fields for reviewed answers, claims, citations,
  abstention, conflicts, source types, confidence, TrustScore correlation,
  and efficiency. These fields need actual system outputs and judgments.
- A 13-question diabetes development retrieval experiment with document and
  section judgments and BM25, dense, and RRF hybrid baselines.
- A checksum-verified BEIR NFCorpus test importer and measured three-system
  biomedical article-retrieval benchmark with graded nDCG, MAP, precision,
  recall, hit rate, diagnostics, and paired intervals.
- A frozen 120-question route pilot with source-linked proxy document judgments,
  120 MedlinePlus pages, BM25/dense/hybrid runs, and two blinded top-ten passage
  review templates. Human passage relevance and answer reviews remain pending.

## Verification and measured runs

- `python -m pytest -q`: **87 passed** on Python 3.12 in this checkout.
- `python -m ruff check .` and `python -m ruff format --check .`: passed.
- The MedlinePlus development run used five documents, 35 chunks, 13 questions,
  and 39 successful system/question retrievals. See
  [development results](benchmark_run_2026_11_10.md).
- The NFCorpus test used 3,633 documents, 4,153 chunks, 323 test queries, and
  969 successful system/question retrievals. See
  [external benchmark results](nfcorpus_run_2026_11_10.md).
- The route pilot used 120 documents, 681 chunks, 120 questions, and 1,995
  pooled passages. See [pilot results](route_pilot_run_2026_11_10.md).

Generated corpora and JSON reports are ignored by Git. The tracked scripts,
question judgments, manifests produced at run time, and run guides specify how
to reproduce them. The live MedlinePlus pages may change; retain the corpus
snapshot and input hashes when comparing development runs. NFCorpus preparation
verifies the published archive checksum.

## Scope of the result

These are **retrieval** results. They do not score a generated medical answer,
the proposed base LLM/RAG/full-system comparison, graph retrieval, TrustScore,
guardrails, or clinical safety. The proposal and presentation describe those as
planned work. See the [proposal status audit](project_status.md),
[evaluation guide](evaluation_agent.md), and the two run guides for exact commands.
