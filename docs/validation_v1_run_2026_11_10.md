# TrustMedAI validation-v1 — run 001, 2026-11-10

BM25, Dense and Hybrid completed all **3 reviewed validation questions** (9/9 retrievals). The `validation-v1` and `test-v1` judgments are frozen in the [v2 release](../data/eval/releases/v2/README.md). **Test was not queried or scored.** NFCorpus remains a separate external benchmark and is not pooled here.

This is a small, single-AI-reviewed pilot, not clinical validation. All three systems have document P@1 and MRR of 1.0000, but section results and graded relevance reveal different behavior. Hybrid has the highest observed nDCG@5 at both levels; the paired nDCG intervals include zero, so these data do not establish superiority. No retrieval settings were tuned or changed.

## Frozen judgments and leakage

The initial held-out v1 questions had no relevance labels. A source review was completed before retrieval, with a 0/1/2 rubric and evidence snippets in [review.json](../data/eval/releases/v2/review.json). This is independently authored AI annotation; no human review, medical consensus, second-rater agreement, or kappa is claimed. Validation has 8 positive document judgments and 16 positive section units; test has 8 and 27. Development bytes and all question identities/splits remain unchanged.

Validation-002 is interpreted as recognizing a severe/worsening episode, rather than predicting severity from ordinary early symptoms. General warning signs earn partial relevance, not proof of severe disease. This interpretation preserves wording and is frozen in the audit. Component-only medication evidence receives partial credit where appropriate. Known test/development topic overlap is documented; test results, when eventually authorized, will not establish independent-topic generalization.

Full-release preflight: **REVIEW (1), FAIL (0)**. Development q002 exactly matches a MedlinePlus FAQ heading. The source-manifest provenance and reviewer disposition are retained; the report remains REVIEW. There are no validation/test exact-containment findings. These limited checks do not prove absence of semantic or pretraining leakage.

## Protocol and metric definitions

Rank chunks with the existing retrievers, then retain each document or exact section unit at its first occurrence. K means K unique documents/section units, not K chunks. Document identity uses source IDs; section identity uses source ID plus full stored section path. Untitled regions use `[unsectioned]` rather than being dropped. Section grading is region-level: a different chunk under a relevant broad heading can receive credit. These values are not passage-level grounding scores.

Grades > 0 count as binary relevant for precision, recall and observed reciprocal rank. Precision divides by K, including when fewer than K items exist. Recall divides by every positive unit in the reviewed corpus, not a retrieved pool. nDCG uses `2**grade - 1` and ideal ordering of all positive grades. Document grade is the maximum positive section grade. Values below are macro means over the same three questions; errors would contribute zero to all-query views.

The existing full-depth adapter requests 205 chunks. BM25 returns only positively scored matches (170, 189 and 195 chunks respectively); Dense and Hybrid return 205 each. All runs return all 13 unique documents. MRR is therefore full-document-ranking MRR here, and observed section MRR over each returned ranking. Hybrid internally expands candidates with top_k, giving an effective depth of **205**, although its configured candidate_k is 20. This run does not measure a default top-five Hybrid call with 20 candidates.

## Document metrics

| System | K | Precision@K | Recall@K | Graded nDCG@K |
| --- | ---: | ---: | ---: | ---: |
| bm25 | 1 | 1.0000 | 0.5278 | 0.7778 |
| bm25 | 3 | 0.6667 | 0.8333 | 0.8600 |
| bm25 | 5 | 0.4667 | 0.9167 | 0.8628 |
| dense | 1 | 1.0000 | 0.5278 | 1.0000 |
| dense | 3 | 0.5556 | 0.7500 | 0.8231 |
| dense | 5 | 0.4000 | 0.8333 | 0.8321 |
| hybrid | 1 | 1.0000 | 0.5278 | 1.0000 |
| hybrid | 3 | 0.6667 | 0.8333 | 0.8330 |
| hybrid | 5 | 0.4667 | 0.9167 | 0.8782 |

## Section metrics

| System | K | Precision@K | Recall@K | Graded nDCG@K |
| --- | ---: | ---: | ---: | ---: |
| bm25 | 1 | 0.6667 | 0.1944 | 0.4444 |
| bm25 | 3 | 0.6667 | 0.4630 | 0.5208 |
| bm25 | 5 | 0.6000 | 0.6944 | 0.6341 |
| dense | 1 | 0.6667 | 0.1481 | 0.4444 |
| dense | 3 | 0.5556 | 0.3796 | 0.5520 |
| dense | 5 | 0.4000 | 0.4907 | 0.5410 |
| hybrid | 1 | 0.6667 | 0.1481 | 0.4444 |
| hybrid | 3 | 0.7778 | 0.5741 | 0.6449 |
| hybrid | 5 | 0.6000 | 0.6944 | 0.6833 |

## MRR, coverage and failures

| System | Document MRR | Observed section MRR | Completed | Coverage | Failure rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| bm25 | 1.0000 | 0.8333 | 3/3 | 100% | 0% |
| dense | 1.0000 | 0.8333 | 3/3 | 100% | 0% |
| hybrid | 1.0000 | 0.8333 | 3/3 | 100% | 0% |

Coverage means a non-error retrieval record exists; it is not answer correctness or relevant-evidence coverage. There were no retrieval exceptions. The historical CDC overview HTTP 403 in the ingestion ledger is a corpus-preparation failure, not one of these query failures. Successful-only and all-query metrics coincide because no query failed.

## Paired comparisons

Question-level paired percentile bootstrap, **seed 573, 1,000 resamples**, with each resample preserving the systems’ pairing. These are descriptive 95% intervals for three curated questions, not calibrated population-level significance tests. Full P/R/nDCG-at-K and MRR comparisons are in the local JSON report.

| Level | A − B | nDCG@5 difference | 95% bootstrap interval |
| --- | --- | ---: | --- |
| Document | bm25 − dense | +0.0307 | [-0.1854, +0.2774] |
| Document | bm25 − hybrid | -0.0154 | [-0.1369, +0.0907] |
| Document | dense − hybrid | -0.0460 | [-0.1867, +0.0486] |
| Section | bm25 − dense | +0.0931 | [-0.2840, +0.6097] |
| Section | bm25 − hybrid | -0.0492 | [-0.2483, +0.2006] |
| Section | dense − hybrid | -0.1423 | [-0.4092, +0.0357] |

All document MRR differences are 0 with interval [0, 0]. All mean section MRR differences are also 0; BM25 differs per question, producing intervals [−0.5, +0.5] versus Dense/Hybrid, while Dense versus Hybrid is [0, 0]. A zero-width interval on this tiny observed sample is not evidence of population equivalence.

## Failure cases and annotation limits

- **validation-001, test comparison:** BM25 ranks the FPG-only source first (grade 1), so binary P@1 is perfect while graded nDCG@1 is 0.3333. Dense and Hybrid rank a grade-2 source first. This is a relevance-depth difference hidden by binary document scores.
- **validation-002, severity recognition:** BM25’s first document is relevant, but its first chunk is a LANTUS contraindication without the requested recognition signs. Its section P@1 is 0. Dense/Hybrid first retrieve ordinary warning signs (grade 1) and the direct severe-symptom passage at chunk rank 2. Dense also places broad diabetes symptom pages above several other relevant sources; its document Recall@5 is 0.5000 for this question, versus 0.7500 for BM25/Hybrid.
- **validation-003, label navigation:** Dense/Hybrid find the correct parent label at document rank 1, but both initially retrieve the broad `DRUG INTERACTIONS` region, which is not a positive section for this task. The first reviewer-cited representative supporting chunk is at rank 1 for BM25, 10 for Dense and 2 for Hybrid. This diagnostic concerns the cited representative set, not an exhaustive passage-level relevance ranking.
- **Broad/missing headings:** actual label subsection 2.4 is in an untitled region, and subsection 5.2 appears under `DOSAGE FORMS AND STRENGTHS` metadata. A section hit can therefore be credited for an unrelated chunk sharing that label. The corpus and chunker were left unchanged. Fixing segmentation would require a separately coordinated implementation change and a new reviewed snapshot.
- **Scope:** the benchmark measures retrieval only. It does not score generated answers, claim support, citations, routing, agents, abstention, TrustScore, medical safety, or storage equivalence. Existing storage/vector parity findings were not rerun here.

## Reproduction and fingerprints

Integration baseline: `4ab88fc`. Run Git HEAD: `0804464f3957668bb8d92a0b6dbcaa4b31b47c92` with evaluation changes uncommitted; `working_tree_status` and a byte-for-byte runtime/evaluator source snapshot are retained in the local run. Use that snapshot to reproduce the exact run even if later formatting or code changes occur.

| Input | SHA-256 |
| --- | --- |
| Frozen v2 manifest fingerprint | `cc05344b28a47a4b70c7cea5d87664383bd11281741f4fc47b7f2f7f0658c84f` |
| validation-v1 JSONL | `b7e57da0a067d42715ae0dbf957d8c01cf167fc8f1f896c277b7cb072fd635e8` |
| test-v1 JSONL (verified, unscored) | `9853ae5d012e04da8dd306c2978b0ea393f0ed9f5eb5cdd79bef7035e7a05303` |
| Frozen source-review audit | `f376addb4de02a53ae03b9ef5e7f2e2dfafefaca0fd4ba22bee0c2c63c0a0727` |
| Raw corpus JSONL | `f43e4fea6830ab865532e0307a8b800930189d20364a29dcfe0ee3e79d95a0c3` |
| Cleaned corpus JSONL | `52f5875a2c2c588d2fbae1431c3fb7a1dd2d1955c4328a19f76146b3ee7a5ceb` |
| Chunk JSONL | `7631f689f430cad84d7d8ceea4eb036795c618d07f733055697c669158f35e05` |
| Canonical corpus fingerprint | `7928c5459040865bc11191624ed1873bcaeefe58d07a80bc6c3ea84ecc112233` |
| Retrieval config YAML | `0f5054ab56fd9c8330b9026ccaf3a1abd1e36f2f553a8602e3249445eff042af` |
| Canonical validation records | `599e287fbc341b3569450ff6a453ea10d1e04fc207e09114cd3eb73bb1c8e796` |
| Canonical predictions fingerprint | `2d3ef487237a047d3877121a506cb678d1bce18e75a392eddac77d88b6047a0c` |
| report.json file | `bde6e7492e3169b5c41a6a4a18a7f591ba466764e00714c5489b82471ad8b7f1` |
| predictions.jsonl file | `375f508ba5e09f214a652d5b399af286f41cc05482849b62e9fd375e23abace8` |

Artifact verification reproduced cleanup and all 205 chunks **in memory** from the supplied raw/cleaned records. The raw-byte hash matches the supplied manifest summary. The summary’s corpus-config hash matches the current YAML serialized with CRLF; this checkout uses LF. The original failure and every source document/label version are retained in provenance. Nothing was fetched again or rewritten.

Runtime: Python 3.12.14; trustmed-ai 0.1.0, pydantic 2.14.3, numpy 2.5.4, sentence-transformers 5.7.0, torch 2.15.0.

Encoder: `sentence-transformers/multi-qa-mpnet-base-cos-v1`, resolved/pinned revision `d51b22a1dfa8184e9258074e56e2875e50612dca`, CPU, 768 dimensions, max sequence length 512, normalized embeddings, batch size 16. Corpus encoding is **on demand**; Sol vectors were not supplied. BM25: lowercase=true, stopword removal=false, k1=1.5, b=0.75. Hybrid: rrf_k=60, configured candidate_k=20, effective full-depth candidates=205. Chunking settings remain 220 target / 300 maximum / 40 overlap / 40 minimum words with section preservation.

```sh
.venv/bin/python scripts/evaluate_release.py verify --release data/eval/releases/v2
.venv/bin/python scripts/run_validation_benchmark.py \
  --release data/eval/releases/v2 \
  --corpus data/cleaned/expanded_documents.jsonl \
  --chunks data/chunks/expanded_chunks.jsonl \
  --config configs/retrieval.yaml --seed 573 --bootstrap-samples 1000 \
  --output data/reports/validation_v1_run_002
```

Choose a fresh output path. Local run artifacts (ignored by Git): `data/reports/validation_v1_run_001/report.json`, `predictions.jsonl`, and `source/`. Keep the corpus, chunks, manifests, and frozen release alongside them; hashes alone cannot reconstruct inputs. Fresh-run latency and file hashes containing timing values can vary. Exact recomputation of the saved predictions matched both document and section metrics; all recorded source/input hashes were verified.

Local checks: **110 passed, 1 skipped** (live PostgreSQL integration was not configured). Ruff lint/format and Git whitespace checks pass. No additional model run was needed to verify the saved predictions. Test judgments remain frozen, with no test predictions generated.
