# Report A — Milestones 10–12

## Implementation

The original question file and shared schemas remain unchanged. Added a deterministic
title-to-ID bridge, configurable chunk-level RRF hybrid, conversion/search/comparison
CLIs, versioned section judgments, section metrics, offline tests, and these reports.
Modified the benchmark evaluator and CLI, retrieval config, README/evaluation guide,
ignore rules, and existing evaluator tests (REVIEW behavior and formatting).
No dependencies, branches, commits, pushes, GPU/HPC jobs, KG, agents, TrustScore,
terminology integrations, generation, verification, or clustering were added.

RRF adds reciprocal base ranks with k=60. Candidate depth is configurable (default 20)
and grows above final top_k where possible. Full-ranking evaluation requests all 35
candidates; manual top-three searches use depth 20. Ties use best base rank then chunk
ID. Provenance and individual ranks remain in RetrievalResult metadata.

The bridge fails on unknown or ambiguous titles, duplicate document IDs, or missing
titles. Generated canonical records remain ignored. The original 13 questions are the
single question authority; the v2 judgment file retains their exact wording and document
labels. Section annotations were frozen from question intent before retrieval. They
need independent review. A1C's two questions have no section label. Section K counts
unique (document title, heading) pairs; merged headings are expanded in source order.
This differs from chunk ranks shown in manual search results.

Leakage: **PASS 0, REVIEW 1, FAIL 0** in this run. The legitimate q002 heading is REVIEW
and evaluation continues. Explicit benchmark metadata, answer-key records, and labeled
answer-key text abort with FAIL. Preflight is heuristic and cannot prove absence of
leakage or model pretraining overlap. FAIL aborts do not write a scored report.

Old metric fields retain eligible-case semantics. Each group now includes success-only
and all-query retrieval views plus counts, coverage, and failure rate. A timeout scores
zero in the all-query view. **All three systems completed 13/13 queries: coverage 1.0,
failure rate 0.0.** Thus both views coincide in this real run.

## Document-level results (13 questions)

| Metric | BM25 | Dense | Hybrid |
| --- | ---: | ---: | ---: |
| precision@1 | 0.6923 | 1.0000 | 0.9231 |
| precision@3 | 0.3590 | 0.3590 | 0.3590 |
| precision@5 | 0.2154 | 0.2154 | 0.2154 |
| recall@1 | 0.6538 | 0.9615 | 0.8846 |
| recall@3 | 1.0000 | 1.0000 | 1.0000 |
| recall@5 | 1.0000 | 1.0000 | 1.0000 |
| reciprocal_rank_observed | 0.8462 | 1.0000 | 0.9615 |

## Section-level results (11 judged questions; 11/13 coverage)

| Metric | BM25 | Dense | Hybrid |
| --- | ---: | ---: | ---: |
| precision@1 | 0.3636 | 0.9091 | 0.7273 |
| precision@3 | 0.2121 | 0.3333 | 0.3333 |
| precision@5 | 0.1455 | 0.2182 | 0.2000 |
| recall@1 | 0.3182 | 0.8636 | 0.6818 |
| recall@3 | 0.5455 | 0.9091 | 0.9091 |
| recall@5 | 0.6364 | 1.0000 | 0.9091 |
| reciprocal_rank_observed | 0.5221 | 0.9318 | 0.8160 |

Dense remains strongest on this small corpus. Hybrid improves over BM25 but does not
beat dense. Dense document MRR is 1.0; hybrid is 0.9615. Document success is not section
success: section MRR is lower for every system. No judgments were altered after results.
These are observed-ranking reciprocal-rank means, not clinical correctness scores.

## Per-query first relevant ranks

None means unjudged at section level or no observed section hit; the JSON distinguishes
unjudged scores (null) from judged misses (reciprocal rank zero).

| Question | BM25 document / section rank | Dense document / section rank | Hybrid document / section rank |
| --- | --- | --- | --- |
| q001 | 2 / 2 | 1 / 1 | 1 / 1 |
| q002 | 2 / 2 | 1 / 1 | 1 / 1 |
| q003 | 1 / 1 | 1 / 1 | 1 / 1 |
| q004 | 1 / 1 | 1 / 1 | 1 / 1 |
| q005 | 2 / None | 1 / None | 2 / None |
| q006 | 1 / None | 1 / None | 1 / None |
| q007 | 1 / 1 | 1 / 1 | 1 / 1 |
| q008 | 1 / 5 | 1 / 1 | 1 / 1 |
| q009 | 1 / 1 | 1 / 1 | 1 / 1 |
| q010 | 1 / 11 | 1 / 1 | 1 / 2 |
| q011 | 2 / 6 | 1 / 1 | 1 / 1 |
| q012 | 1 / 7 | 1 / 4 | 1 / 7 |
| q013 | 1 / 7 | 1 / 1 | 1 / 3 |

## Requested manual top-three comparison (chunk ranks)

### What does an A1C test measure?

| Rank | BM25 | Dense | Hybrid |
| --- | --- | --- | --- |
| 1 | Diabetes Type 2 — How is type 2 diabetes diagnosed? | A1C — whole article | Diabetes Type 2 — How is type 2 diabetes diagnosed? |
| 2 | A1C — whole article | Diabetes Type 2 — How is type 2 diabetes diagnosed? | A1C — whole article |
| 3 | Metformin — What other information should I know? / Brand names | Diabetes and kidney disease — Exams and Tests | Diabetes — What are the symptoms of diabetes? / How is diabetes diagnosed? |

### What kidney tests are used for people with diabetes?

| Rank | BM25 | Dense | Hybrid |
| --- | --- | --- | --- |
| 1 | A1C — whole article | Diabetes and kidney disease — Exams and Tests | Diabetes and kidney disease — Support Groups / Outlook (Prognosis) / When to Contact a Medical Professional / Alternative Names / Patient Instructions |
| 2 | Diabetes Type 2 — What are the treatments for type 2 diabetes? | Diabetes and kidney disease — Support Groups / Outlook (Prognosis) / When to Contact a Medical Professional / Alternative Names / Patient Instructions | Diabetes and kidney disease — Exams and Tests |
| 3 | Diabetes and kidney disease — Support Groups / Outlook (Prognosis) / When to Contact a Medical Professional / Alternative Names / Patient Instructions | Diabetes Type 2 — How is type 2 diabetes diagnosed? | Diabetes Type 2 — How is type 2 diabetes diagnosed? |

### What are side effects of metformin?

| Rank | BM25 | Dense | Hybrid |
| --- | --- | --- | --- |
| 1 | Metformin — What side effects can this medication cause? | Metformin — What side effects can this medication cause? | Metformin — What side effects can this medication cause? |
| 2 | Metformin — Other uses for this medicine / What special precautions should I follow? / What special dietary instructions should I follow? | Metformin — IMPORTANT WARNING: | Metformin — IMPORTANT WARNING: |
| 3 | Metformin — IMPORTANT WARNING: | Metformin — Other uses for this medicine / What special precautions should I follow? / What special dietary instructions should I follow? | Metformin — Other uses for this medicine / What special precautions should I follow? / What special dietary instructions should I follow? |

### What are symptoms of type 2 diabetes?

| Rank | BM25 | Dense | Hybrid |
| --- | --- | --- | --- |
| 1 | Diabetes Type 2 — What are the symptoms of type 2 diabetes? | Diabetes Type 2 — What are the symptoms of type 2 diabetes? | Diabetes Type 2 — What are the symptoms of type 2 diabetes? |
| 2 | Diabetes — What are the symptoms of diabetes? / How is diabetes diagnosed? | Diabetes — What are the symptoms of diabetes? / How is diabetes diagnosed? | Diabetes — What are the symptoms of diabetes? / How is diabetes diagnosed? |
| 3 | Diabetes — What are the types of diabetes? | Diabetes Type 2 — How is type 2 diabetes diagnosed? | Diabetes Type 2 — How is type 2 diabetes diagnosed? |


## Validation and limitations

- Full offline suite: **78 passed**, with explicit writable basetemp and pytest cache disabled.
- Added section rank-two arithmetic check: targeted tests **4 passed**.
- Ruff lint and format checks: passed. Git whitespace: passed.
- Canonical bridge, three real retrievers, fixed 13-query comparison and all four manual
  queries were run. Model: the existing pinned multi-qa-mpnet-base-cos-v1, local CPU.
- Temporary environment was recreated at C:/Users/prath/AppData/Local/Temp/tm12 because
  the previous temporary environment had been removed. No global packages were installed.
- Generated diagnostics: data/reports/milestones_10_12.json (ignored), with evidence
  previews, per-query ranks, failure views, bootstrap intervals, and fingerprints.
- Limitations: five documents, 13 questions, 11 section judgments, heuristic heading
  boundaries, uncalibrated nearest-neighbor relevance, and non-independent annotations.
  Scores cannot establish medical safety or generalization. RRF parameters were not tuned.
- Recommended next milestone: expand and freeze the corpus and an independently reviewed
  held-out document/section evaluation set; compare the unchanged three baselines before
  adding terminology or reasoning stages. No next milestone has been started.

## Working-tree file inventory

```text
 M .gitignore
 M README.md
 M configs/retrieval.yaml
 M docs/evaluation_agent.md
 M scripts/evaluate_agent.py
 M src/trustmed/evaluation/benchmark_agent.py
 M src/trustmed/retrieval/config.py
 M tests/test_benchmark_agent.py
?? data/eval/dev_retrieval_judgments_v2.jsonl
?? docs/milestones_10_12_explained.md
?? scripts/compare_three.py
?? scripts/convert_dev_benchmark.py
?? scripts/search_hybrid.py
?? src/trustmed/evaluation/dev_bridge.py
?? src/trustmed/evaluation/section_metrics.py
?? src/trustmed/retrieval/hybrid.py
?? tests/test_milestones_10_12.py
```
