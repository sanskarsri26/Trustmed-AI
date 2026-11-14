# Evaluation results — November 14, 2026

The expanded snapshot reproduces the historical passage-level retrieval gains,
but better pooled retrieval does not imply better sufficient evidence at rank
one. The complete matched live engineering comparison ran successfully on eight
questions per system. Independent answer and claim review remains pending.

## Verification

- All 37 entries in the handoff SHA-256 manifest matched.
- PostgreSQL imported 59 authoritative documents and 468 chunks; Neo4j projected
  their curated entities and provenance. The saved embedding artifact and Voyager
  passed startup checks.
- Python: **298 passed, 3 skipped**. The default skips are opt-in integrations.
- Explicit PostgreSQL/Neo4j test run: **7 passed**, using isolated test data.
- Frontend: **50 passed** after installing locked dependencies.
- Ruff lint, formatting and Git whitespace checks passed.

## Retrieval: fresh runs and reviewed passages

Both corpora were rerun with BM25, Dense, Hybrid/RRF and graph augmentation.
**All 104 top-five rankings** (13 questions × 4 retrievers × 2 corpora) matched
the bundled historical rankings exactly. The existing internal passage pool
therefore covers these fresh top-five results without changing the pool.

There are 161 distinct judged query/passage pairs: 83 irrelevant, 42 partial and
36 directly sufficient. The table uses macro passage metrics at five and the
same shared pool for both corpus sizes. Each cell is 13 documents → 59 documents.

| Retriever | Precision@5 | Pooled Recall@5 | Pooled F1@5 | nDCG@5 | Directly sufficient @1 |
| --- | --- | --- | --- | --- | --- |
| BM25 | .508 → .585 | .451 → .497 | .463 → .520 | .471 → .535 | .231 → .385 |
| Dense | .554 → .631 | .507 → .573 | .512 → .582 | .640 → .736 | .769 → .769 |
| Hybrid/RRF | .569 → .708 | .511 → .623 | .522 → .643 | .649 → .725 | .692 → .615 |
| Graph-augmented | .569 → .692 | .511 → .608 | .522 → .628 | .658 → .738 | .769 → .692 |

Observed pooled MRR is .615 → .833 for BM25, .962 → .962 for Dense,
.962 → .962 for Hybrid, and 1.000 → 1.000 for graph augmentation. Rank-one
partial relevance can improve MRR while directly sufficient evidence worsens.
These are development results from one internal review, not independently
adjudicated or held-out results. Recall is bounded to the shared judged pool.

Across 65 expanded-corpus top-five slots per retriever, MedlinePlus contributes
39 BM25, 39 Dense, 41 Hybrid and 40 graph-augmented passages. CDC contributes
19, 17, 15 and 16; DailyMed contributes 7, 9, 9 and 9. The reports also retain
per-query duplicate-document slots, duplicate chunks, high lexical overlap,
source concentration and direct-evidence ranks. A repeated source is a
concentration observation, not proof of low quality.

Local artifacts:

- `data/reports/comprehensive_fresh_13_20261114/`
- `data/reports/comprehensive_fresh_59_20261114/`
- `data/reports/comprehensive_fresh_pooled_20261114.json` (existing scorer and intervals)
- `data/reports/comprehensive_handoff_20261114.json` (direct sufficiency, F1, crowding, paired deltas)

## Matched live comparison

The final run used the same configured Voyager model, temperature, token cap,
question set and authoritative snapshot for both retrieval-based systems.
The base LLM received no retrieved passages. Prompt/source files, calibration,
retrieval settings, artifact manifests and runtime versions are fingerprinted.
The frozen logistic calibration was not refit.

| System | Completed outputs | p50 response | p95 response | Voyager tokens |
| --- | --- | --- | --- | --- |
| TrustMedAI | 8/8 | 9.34 s | 13.64 s | 21,402 |
| Baseline hybrid RAG | 8/8 | 6.23 s | 8.60 s | 40,344 |
| Base LLM | 8/8 | 3.44 s | 4.16 s | 2,603 |

The query encoder warmup took 6.85 seconds outside response timing. Percentiles
use nearest rank; with eight observations p95 is the maximum. All 42 full-system
calls and all eight calls per baseline supplied prompt/completion/total usage.
The full system bounded its grounding context more tightly than baseline RAG;
that helps explain its lower total tokens despite more calls. These are single,
fixed-order engineering runs, not statistically reliable performance rankings.
Transport/schema completion does not establish answer quality.

Full-system engineering routing accuracy was **6/8 (75%)**. Both blood-ketone
and C-peptide questions missed the expected lab specialist because curated
terminology did not resolve them. The blood-ketone case still produced a factual
answer through retrieval; C-peptide abstained. The mixed metformin/HbA1c case
and greeting also abstained. No reviewed `should_abstain` labels were assigned,
so abstention precision/recall and clinical appropriateness remain unscored.

All eight displayed full-system score contracts passed. The five factual
answers scored approximately 8.38–8.40; the three abstentions had null scores.
Clinical citation IDs and canonical source mappings passed deterministic checks
on all five factual answers. These checks do not establish passage entailment.
The narrow score range is consistent with the existing support-heavy
calibration; this run does not validate calibration against fresh labels.

Final artifacts: `data/reports/final_matched_schema_20261114/`.

## Memory, anecdote separation and failures

The live four-turn conversation resolved the medication pronoun to Metformin,
switched to A1C, and resolved the final measurement pronoun to HbA1c. All four
turns produced factual answers. Automated regressions also cover corrections,
ambiguity, isolation, long histories, fresh retrieval and assistant assertions
being excluded from medical evidence. These are engineering checks, not human
memory-accuracy estimates.

The synthetic experience smoke retrieved one P passage and published one
anecdotal observation. Its P evidence stayed outside clinical claims and the
TrustScore evidence inventory. The score-invariance regression additionally
compares controlled score pairs; the separate live smoke alone cannot establish
causal score invariance.

Early runs exposed a local Docker shutdown and a baseline schema mismatch.
Those pilot directories are retained locally and are excluded from the final
matched comparison. The runner now records graph degradation, preserves
per-question failures and retains known token usage on malformed responses.
Baselines request Voyager's advertised structured schema. Existing regressions
cover provider failures/retries, invalid evidence, artifact incompatibility,
malformed output and withheld unsupported claims. Services were healthy again
for the final graph-enabled measurements. Exhaustive production chaos testing
was not performed.

Local smoke artifacts are `comprehensive_smoke_audit_20261114.jsonl`,
`comprehensive_experience_audit_20261114.jsonl`, and
`comprehensive_memory_live_20261114.jsonl` under `data/reports/`.

## Remaining review

Fresh independently reviewed claim support, citation entailment, answer
relevance, abstention correctness and memory labels are still needed. The
reporting code preserves their denominators and separates internal human,
independent human and model review cohorts. Brier/ECE, score ordering and other
review-dependent values remain unscored until those labels exist. No held-out
split was scored, no clinical-safety claim is made, and no quality winner among
the three answer systems is established by this engineering run.

See [the run and review guide](comprehensive_evaluation.md) for reproduction and
annotation contracts. Raw responses, conversations, credentials and runtime
artifacts remain local; this report contains only aggregate engineering results.
