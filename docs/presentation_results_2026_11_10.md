# Presentation results pack — TrustMedAI, November 10, 2026

Use slides 1–5 for the main results story; the appendices separate earlier development and source-linked proxy experiments. All aggregate numeric results, paired intervals and source report hashes are in [results_2026_11_10.json](results_2026_11_10.json). Never average local validation, NFCorpus, development or proxy scores into an overall performance number.

## Slide 1 — What has been measured

| Evaluation | Corpus | Queries | Judgment type | Presentation status |
| --- | --- | ---: | --- | --- |
| Current TrustMedAI validation-v1 | 13 documents / 205 chunks | 3 | Source-grounded graded document/section labels, one AI reviewer | Current local pilot result |
| TrustMedAI test-v1 | Same frozen snapshot | 3 | Reviewed and frozen by the same AI reviewer | **Unqueried and unscored** |
| External NFCorpus test | 3,633 documents / 4,153 chunks | 323 | Original graded relevance judgments | Separate external retrieval result |
| Historical development | 5 documents / 35 chunks | 13 | Legacy document labels; section labels on 11 queries | Debugging/tuning context only |
| Expanded-corpus development/parity | 13 documents / 205 chunks | 13 | Legacy development labels | Engineering/parity evidence only |
| Separate route pilot | 120 source pages / 681 chunks | 40 dev + 80 test | Source-URL document proxy; passage review pending | Appendix only; not routing accuracy |

**Suggested narration:** “We evaluated retrieval at document and section level, used a separate biomedical external benchmark, and kept our reviewed local test split unscored. We have not yet evaluated generated medical answers.”

## Slide 2 — Current local validation: document retrieval

Frozen `validation-v1`, three questions, 8 positive document labels. Positive grades: 1 = partial, 2 = direct evidence. Binary precision/recall/MRR use grade > 0; nDCG uses exponential gain. Results are macro means.

| Metric | BM25 | Dense | Hybrid |
| --- | ---: | ---: | ---: |
| Precision@1 | 1.0000 | 1.0000 | 1.0000 |
| Precision@3 | 0.6667 | 0.5556 | 0.6667 |
| Precision@5 | 0.4667 | 0.4000 | 0.4667 |
| Recall@1 | 0.5278 | 0.5278 | 0.5278 |
| Recall@3 | 0.8333 | 0.7500 | 0.8333 |
| Recall@5 | 0.9167 | 0.8333 | 0.9167 |
| Graded nDCG@1 | 0.7778 | 1.0000 | 1.0000 |
| Graded nDCG@3 | 0.8600 | 0.8231 | 0.8330 |
| Graded nDCG@5 | 0.8628 | 0.8321 | 0.8782 |
| MRR (observed ranking) | 1.0000 | 1.0000 | 1.0000 |

**Coverage: 3/3 per system (100%); failure rate: 0%.**

**Suggested narration:** “All three systems found a relevant parent document at rank one. Graded metrics distinguish partially helpful sources from directly answering sources. Hybrid’s observed nDCG@5 was 0.8782, but three questions do not establish a winner.”

## Slide 3 — Current local validation: section retrieval

16 positive section units. Deduplicate by document ID and complete stored section path. Untitled regions are included as `[unsectioned]`. K is the number of unique sections, not chunks.

| Metric | BM25 | Dense | Hybrid |
| --- | ---: | ---: | ---: |
| Precision@1 | 0.6667 | 0.6667 | 0.6667 |
| Precision@3 | 0.6667 | 0.5556 | 0.7778 |
| Precision@5 | 0.6000 | 0.4000 | 0.6000 |
| Recall@1 | 0.1944 | 0.1481 | 0.1481 |
| Recall@3 | 0.4630 | 0.3796 | 0.5741 |
| Recall@5 | 0.6944 | 0.4907 | 0.6944 |
| Graded nDCG@1 | 0.4444 | 0.4444 | 0.4444 |
| Graded nDCG@3 | 0.5208 | 0.5520 | 0.6449 |
| Graded nDCG@5 | 0.6341 | 0.5410 | 0.6833 |
| MRR (observed ranking) | 0.8333 | 0.8333 | 0.8333 |

**Coverage: 3/3 per system (100%); failure rate: 0%.**

**Suggested narration:** “Finding the right document does not guarantee finding the right evidence. Section nDCG@5 was 0.6341 for BM25, 0.5410 for Dense and 0.6833 for Hybrid. Broad extracted headings can still over-credit individual passages.”

**Concrete example:** for the insulin-label navigation question, all systems returned the correct document first. Dense and Hybrid initially retrieved an unrelated broad section. The first reviewer-cited representative supporting chunk appeared at ranks 1, 10 and 2 for BM25, Dense and Hybrid respectively. This is a diagnostic over the cited representative set, not a completed passage-level evaluation.

**Local paired bootstrap nDCG@5 differences** (A minus B; seed 573, 1,000 paired question resamples):

| Level | A − B | Difference | 95% interval |
| --- | --- | ---: | --- |
| Document | bm25 − dense | +0.0307 | [-0.1854, +0.2774] |
| Document | bm25 − hybrid | -0.0154 | [-0.1369, +0.0907] |
| Document | dense − hybrid | -0.0460 | [-0.1867, +0.0486] |
| Section | bm25 − dense | +0.0931 | [-0.2840, +0.6097] |
| Section | bm25 − hybrid | -0.0492 | [-0.2483, +0.2006] |
| Section | dense − hybrid | -0.1423 | [-0.4092, +0.0357] |

All these intervals include zero. Describe them as small-sample descriptive intervals; do not claim statistical superiority.

## Slide 4 — External NFCorpus: separate biomedical retrieval benchmark

323 test queries, 3,633 documents, 4,153 chunks, 12,334 positive graded judgments. This uses the TrustMed chunk-first document-ranking protocol with a 1,000-chunk candidate depth, not a standard whole-document BEIR leaderboard submission.

| Metric | BM25 | Dense | Hybrid |
| --- | ---: | ---: | ---: |
| Precision@1 | 0.4272 | 0.4489 | 0.4799 |
| Precision@10 | 0.2155 | 0.2368 | 0.2502 |
| Recall@10 | 0.1500 | 0.1550 | 0.1681 |
| Recall@100 | 0.2361 | 0.2977 | 0.3107 |
| Graded nDCG@10 | 0.3071 | 0.3218 | 0.3452 |
| MAP@100 | 0.1474 | 0.1507 | 0.1735 |
| Observed MRR | 0.5155 | 0.5368 | 0.5678 |

**Coverage: 323/323 per system (100%); 969/969 calls succeeded; failure rate: 0%.**

| Paired nDCG@10 comparison | Difference | 95% bootstrap interval |
| --- | ---: | --- |
| Hybrid − Dense | +0.0234 | [+0.0094, +0.0394] |
| Hybrid − BM25 | +0.0382 | [+0.0264, +0.0501] |

Hybrid’s nDCG@10 improvement is approximately **7.3% relative to Dense** and **12.4% relative to BM25** (relative improvements, not percentage-point improvements). Intervals use 500 paired question resamples, seed 573.

**Suggested narration:** “On the larger external test, Hybrid achieved the best observed nDCG@10: 0.3452 versus 0.3218 for Dense and 0.3071 for BM25. Both Hybrid-minus-baseline paired intervals are positive under this protocol. These are retrieval results, not evidence of clinical answer accuracy.”

**Remaining weakness:** no relevant document in the top 10 for 101 BM25 queries (31.3%), 94 Dense queries (29.1%), and 92 Hybrid queries (28.5%). Zero execution failures does not mean every query retrieved useful evidence.

## Slide 5 — Reproducibility, leakage and current limits

- Frozen local `validation-v1` and `test-v1` annotations, dataset fingerprints, source excerpts and adjudication/interpretation notes are in [releases/v2](../data/eval/releases/v2/README.md). This is **one AI source review**, not human review or inter-rater agreement.
- Local preflight: **REVIEW**, one development FAQ-heading overlap, zero FAIL findings. No held-out exact question-containment findings. NFCorpus preflight: **REVIEW**, eight source-title/topic overlaps, zero FAIL findings. Neither benchmark should be labeled leakage PASS.
- Versioned reports retain input/corpus hashes, retrieval settings, pinned embedding revision, bootstrap seed, runtime versions, predictions and failures. The validation run also retains a copy of the runtime/evaluator source.
- Encoder: `sentence-transformers/multi-qa-mpnet-base-cos-v1`, revision `d51b22a1dfa8184e9258074e56e2875e50612dca`, CPU, 768 dimensions. BM25 k1=1.5, b=0.75; Hybrid RRF k=60.
- Local validation requests all 205 chunks; Hybrid consequently uses effective candidate depth 205 despite configured candidate_k=20. Present these as full-depth benchmark results, not the default top-five/20-candidate behavior.
- Local validation used on-demand corpus encoding because Sol artifacts were not supplied to this checkout. It did not rerun storage or saved-vector parity.
- No runtime retrieval algorithms, model, chunk settings, corpus contents, RRF parameters, storage behavior or embedding generation were changed for these scores.
- Local checks: **110 tests passed, one live PostgreSQL test skipped**; Ruff lint/format and whitespace checks pass. The earlier team handoff separately reported 108 passing tests including live PostgreSQL; do not merge those counts or imply the skipped test ran here.
- Generated-answer correctness, claim grounding, citation quality, routing accuracy, graph retrieval, agent activation, abstention/safety, TrustScore validation and full LLM latency/token costs are **not yet measured**.

**Suggested closing:** “Hybrid is promising on the external retrieval benchmark. The local pilot exposes evidence-localization failures even when document scores look perfect. Our next steps are a larger independently reviewed local validation set and future answer/grounding evaluation; the local held-out test remains untouched.”

## Appendix A — Historical five-document development run

13 development questions; 5 documents / 35 chunks. These results use the older corpus and legacy section scorer, and are not comparable evidence of a gain/loss from corpus expansion. Development is for debugging/tuning only.

| Metric | BM25 | Dense | Hybrid |
| --- | ---: | ---: | ---: |
| Document Precision@1 | 0.6923 | 1.0000 | 0.9231 |
| Document Recall@1 | 0.6538 | 0.9615 | 0.8846 |
| Document Recall@3 | 1.0000 | 1.0000 | 1.0000 |
| Document Recall@5 | 1.0000 | 1.0000 | 1.0000 |
| Document observed MRR | 0.8462 | 1.0000 | 0.9615 |

| Section metric (11/13 judged queries) | BM25 | Dense | Hybrid |
| --- | ---: | ---: | ---: |
| Precision@1 | 0.3636 | 0.9091 | 0.6364 |
| Observed MRR | 0.5541 | 0.9318 | 0.7251 |

39/39 retrievals succeeded; failure rate 0%; section judgment coverage 84.6%. Legacy section scoring splits merged headings and matches titles, unlike current validation.

## Appendix B — Expanded-corpus engineering and parity checks

| Check | Documented result | Evidence level |
| --- | --- | --- |
| Corpus | 13 documents, 205 chunks; 8 MedlinePlus, 3 CDC, 2 DailyMed | Supplied snapshot verified locally |
| Preparation failures | One original CDC overview HTTP 403; zero duplicates | Original ledger, retained rather than silently omitted |
| Snapshot reconstruction | Cleanup and all chunks reproduce exactly in memory | Verified locally; inputs not rewritten |
| Sol full embedding job | Job 841469; COMPLETED 0:0; 205 × 768 float32; 4 min 48 sec | Prior documented engineering run |
| Saved vs on-demand Dense | 13/13 full chunk and document rankings matched | Prior documented development parity run; not rerun here |
| Saved vs on-demand Hybrid | 13/13 full chunk and document rankings matched | Prior documented development parity run; not rerun here |
| File vs PostgreSQL | BM25/Dense/Hybrid full rankings matched on 13 dev queries | Team integration handoff; local parity JSON not supplied; not independently rerun here |

Prior documented expanded development scores:

| System/mode | Document P@1 | Document R@1 | Observed MRR |
| --- | ---: | ---: | ---: |
| Dense, on demand | 0.9231 | 0.8846 | 0.9615 |
| Dense, saved Sol vectors | 0.9231 | 0.8846 | 0.9615 |
| Hybrid, on demand | 0.9231 | 0.8846 | 0.9615 |
| Hybrid, saved Sol vectors | 0.9231 | 0.8846 | 0.9615 |

A separate earlier expanded BM25 smoke run documented P@1 = 0.3077 and observed MRR = 0.5897. These are legacy-label workflow checks, not comprehensively reviewed expanded-corpus quality estimates. Parity means equivalent rankings across implementations, not improved relevance or medical accuracy.

## Appendix C — Separate source-linked route pilot

120 questions (40 per route), 120 source pages / 681 chunks; 40 dev + 80 already-scored proxy test questions. This is a different dataset from the unscored three-question TrustMedAI test-v1. The labels identify the source page only; many questions name its topic. Passage review of **1,995 pooled cases** and reviewer agreement remain pending.

| Split | System | Source-linked P@1 | Source-linked Recall@5 | Observed MRR |
| --- | --- | ---: | ---: | ---: |
| dev (40) | bm25 | 0.8750 | 0.9500 | 0.9076 |
| dev (40) | dense | 0.9500 | 0.9500 | 0.9569 |
| dev (40) | hybrid | 0.9000 | 0.9750 | 0.9417 |
| test (80) | bm25 | 0.9000 | 0.9500 | 0.9206 |
| test (80) | dense | 0.9750 | 0.9875 | 0.9818 |
| test (80) | hybrid | 0.9250 | 0.9375 | 0.9334 |

| Proxy test stratum | Questions | BM25 P@1 | Dense P@1 | Hybrid P@1 |
| --- | ---: | ---: | ---: | ---: |
| Clinical | 26 | 1.000 | 1.000 | 1.000 |
| Drug | 27 | 0.741 | 0.926 | 0.778 |
| Lab | 27 | 0.963 | 1.000 | 1.000 |

360/360 calls succeeded; proxy leakage preflight PASS. This does not certify source-page relevance, passage support or absence of all leakage. **These route strata are not Drug/Clinical/Lab routing accuracy or agent-performance measurements.** No passage nDCG/recall, human agreement or answer-quality score is available yet.

## Appendix D — All external aggregate cutoffs

| Metric | BM25 | Dense | Hybrid |
| --- | ---: | ---: | ---: |
| Precision@1 | 0.4272 | 0.4489 | 0.4799 |
| Precision@3 | 0.3406 | 0.3457 | 0.3798 |
| Precision@5 | 0.2762 | 0.3022 | 0.3189 |
| Precision@10 | 0.2155 | 0.2368 | 0.2502 |
| Precision@100 | 0.0586 | 0.0740 | 0.0788 |
| Recall@1 | 0.0569 | 0.0537 | 0.0605 |
| Recall@3 | 0.1052 | 0.0891 | 0.1137 |
| Recall@5 | 0.1185 | 0.1115 | 0.1331 |
| Recall@10 | 0.1500 | 0.1550 | 0.1681 |
| Recall@100 | 0.2361 | 0.2977 | 0.3107 |
| Graded nDCG@1 | 0.4087 | 0.4262 | 0.4469 |
| Graded nDCG@3 | 0.3640 | 0.3697 | 0.3988 |
| Graded nDCG@5 | 0.3330 | 0.3477 | 0.3717 |
| Graded nDCG@10 | 0.3071 | 0.3218 | 0.3452 |
| Graded nDCG@100 | 0.2658 | 0.2980 | 0.3193 |
| MAP@1 | 0.4272 | 0.4489 | 0.4799 |
| MAP@3 | 0.3244 | 0.3292 | 0.3627 |
| MAP@5 | 0.2710 | 0.2844 | 0.3081 |
| MAP@10 | 0.2204 | 0.2259 | 0.2530 |
| MAP@100 | 0.1474 | 0.1507 | 0.1735 |
| Hit rate@1 | 0.4272 | 0.4489 | 0.4799 |
| Hit rate@3 | 0.5789 | 0.5697 | 0.6223 |
| Hit rate@5 | 0.6130 | 0.6285 | 0.6811 |
| Hit rate@10 | 0.6873 | 0.7090 | 0.7152 |
| Hit rate@100 | 0.7678 | 0.8483 | 0.8421 |

MRR is observed over the bounded returned ranking. Original NFCorpus labels are document-level; no NFCorpus section judgments were created, so section metrics are unscored rather than fabricated.

## Source files

- [Detailed reviewed validation report](validation_v1_run_2026_11_10.md)
- [Frozen review and release](../data/eval/releases/v2/README.md)
- [NFCorpus run and protocol](nfcorpus_run_2026_11_10.md)
- [Historical development run](benchmark_run_2026_11_10.md)
- [Saved-vector parity](saved_embedding_retrieval.md)
- [PostgreSQL persistence and parity procedure](postgresql_persistence.md)
- [Sol embedding run](sol_full_embeddings.md)
- [Route-pilot run](route_pilot_run_2026_11_10.md)
- [Aggregate JSON export, provenance and paired comparisons](results_2026_11_10.json)

Large prediction files, source snapshots and local run reports remain ignored by Git. Retain them with their manifest hashes for exact reproduction. The aggregate JSON export is committed for sharing and slide preparation.
